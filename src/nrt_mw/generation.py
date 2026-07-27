"""Reproducible source-target episode generation."""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass
from pathlib import Path as FilePath
from typing import Any, Iterable

from .distractors import (
    DistractorError,
    build_answer_options,
    literal_source_copy,
)
from .models import (
    FORMAT_VERSION,
    GENERATOR_VERSION,
    Action,
    ArrivalRule,
    Constraints,
    Entity,
    Episode,
    GoalCondition,
    Path,
    Plan,
    Provenance,
    RoleMapping,
    StateVariable,
    Terminology,
    World,
)
from .rendering import render_plan, parse_plan
from .schemas.convergence import (
    MAX_PATHS,
    MAX_SAFE_MAGNITUDE,
    MAX_START_TIME,
    MAX_THRESHOLD,
    MAX_TRANSIT_DELAY,
    MIN_PATHS,
    MIN_USABLE_PATHS,
    SCHEMA_ID,
)
from .solver import solve
from .verifier import verify


class GenerationError(RuntimeError):
    """Raised when bounded rejection sampling cannot produce a sound item."""


@dataclass
class GenerationStats:
    requested: int = 0
    retained: int = 0
    attempts: int = 0
    rejections: dict[str, int] | None = None

    def __post_init__(self) -> None:
        if self.rejections is None:
            self.rejections = {}

    def reject(self, reason: str) -> None:
        assert self.rejections is not None
        self.rejections[reason] = self.rejections.get(reason, 0) + 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "requested": self.requested,
            "retained": self.retained,
            "attempts": self.attempts,
            "rejections": dict(sorted((self.rejections or {}).items())),
        }


_TERMINOLOGIES = (
    Terminology(
        "the xenoric assay",
        "velin pulse",
        "lattice conduit",
        "nexal chamber",
        "quanta",
        "release",
        "reaches",
    ),
    Terminology(
        "the orphic mesh",
        "tavin charge",
        "filament channel",
        "core capsule",
        "units",
        "inject",
        "arrives at",
    ),
    Terminology(
        "the pelagic array",
        "murex flux",
        "ribbon passage",
        "central vesicle",
        "marks",
        "dispatch",
        "enters",
    ),
    Terminology(
        "the caldrin matrix",
        "sorin signal",
        "porous route",
        "focus node",
        "degrees",
        "transmit",
        "contacts",
    ),
    Terminology(
        "the isovan network",
        "narel dose",
        "helical tract",
        "collector body",
        "counts",
        "send",
        "converges on",
    ),
    Terminology(
        "the zephyric system",
        "calyx wave",
        "veined channel",
        "terminal sac",
        "levels",
        "launch",
        "meets",
    ),
)

_SYLLABLES = (
    "ara",
    "bel",
    "cor",
    "dax",
    "eri",
    "fyn",
    "gal",
    "hes",
    "ion",
    "jor",
    "kel",
    "lum",
    "mor",
    "nex",
    "ora",
    "pyr",
    "qua",
    "ryn",
    "sel",
    "tor",
    "uve",
    "vex",
    "wyn",
    "xel",
    "yor",
    "zan",
)


def _invented_names(rng: random.Random, count: int, reserved: set[str]) -> list[str]:
    names: list[str] = []
    while len(names) < count:
        name = (
            rng.choice(_SYLLABLES).capitalize()
            + rng.choice(_SYLLABLES)
            + str(rng.randrange(10, 100))
        )
        if name not in reserved and name not in names:
            names.append(name)
    reserved.update(names)
    return names


def _allocate_exact(total: int, limits: list[int]) -> list[int] | None:
    """Allocate a positive exact total without exceeding per-route limits."""

    if total < len(limits) or total > sum(limits):
        return None
    amounts = [1] * len(limits)
    remaining = total - len(limits)
    for index in range(len(limits) - 1, -1, -1):
        addition = min(remaining, limits[index] - 1)
        amounts[index] += addition
        remaining -= addition
    return amounts if remaining == 0 else None


def _make_convergence_world(
    rng: random.Random,
    world_id: str,
    terminology: Terminology,
    reserved_names: set[str],
    *,
    path_count: int | None = None,
) -> tuple[World, Plan]:
    if path_count is None:
        path_count = rng.randint(MIN_PATHS, MAX_PATHS)
    if not MIN_PATHS <= path_count <= MAX_PATHS:
        raise GenerationError("path_count_out_of_bounds")
    usable_count = rng.randint(MIN_USABLE_PATHS, path_count - 1)
    safe_limits = [rng.randint(2, MAX_SAFE_MAGNITUDE) for _ in range(usable_count)]
    lower_threshold = max(max(safe_limits) + 1, usable_count)
    upper_threshold = min(MAX_THRESHOLD, sum(safe_limits))
    if lower_threshold > upper_threshold:
        raise GenerationError("inadequate_safe_capacity")
    threshold = rng.randint(lower_threshold, upper_threshold)

    delays = [rng.randint(1, MAX_TRANSIT_DELAY) for _ in range(path_count)]
    irrelevant_count = rng.randint(0, 2)
    names = _invented_names(
        rng, path_count * 3 + 1 + irrelevant_count, reserved_names
    )
    goal_entity = Entity(
        id=f"{world_id}:goal",
        name=names[0],
        role="goal",
        kind="goal",
    )
    irrelevant_entities = [
        Entity(
            id=f"{world_id}:irrelevant:{index + 1}",
            name=names[1 + index],
            role=f"irrelevant_observer_{index + 1}",
            kind="irrelevant",
        )
        for index in range(irrelevant_count)
    ]
    entities: list[Entity] = [goal_entity, *irrelevant_entities]
    name_offset = 1 + irrelevant_count
    paths: list[Path] = []
    for index in range(path_count):
        role = f"route_{index + 1}"
        origin = Entity(
            id=f"{world_id}:origin:{index + 1}",
            name=names[name_offset + index],
            role=f"origin_{index + 1}",
            kind="origin",
        )
        middle = Entity(
            id=f"{world_id}:middle:{index + 1}",
            name=names[name_offset + path_count + index],
            role=f"intermediate_{index + 1}",
            kind="intermediate",
        )
        entities.extend((origin, middle))
        usable = index < usable_count
        safe = safe_limits[index] if usable else rng.randint(1, 3)
        capacity = (
            threshold
            if index == 0
            else min(MAX_THRESHOLD, safe + rng.randint(0, 3))
        )
        paths.append(
            Path(
                id=f"{world_id}:path:{index + 1}",
                name=names[name_offset + 2 * path_count + index],
                role=role,
                origin_entity_id=origin.id,
                goal_entity_id=goal_entity.id,
                intermediate_entity_ids=(middle.id,),
                capacity=capacity,
                safety_limit=safe,
                transit_delay=delays[index],
                usable=usable,
            )
        )

    selected_count = 2
    while selected_count <= usable_count and sum(safe_limits[:selected_count]) < threshold:
        selected_count += 1
    if selected_count > usable_count:
        raise GenerationError("constructive_plan_failed")
    amounts = _allocate_exact(threshold, safe_limits[:selected_count])
    if amounts is None:
        raise GenerationError("constructive_plan_failed")
    common_arrival = max(delays[:selected_count]) + rng.randint(0, 1)
    starts = [common_arrival - delay for delay in delays[:selected_count]]
    if any(start < 0 or start > MAX_START_TIME for start in starts):
        raise GenerationError("constructive_schedule_out_of_bounds")

    plan = Plan(
        tuple(
            Action(paths[index].id, amounts[index], starts[index])
            for index in range(selected_count)
        ),
        provenance="constructed_gold",
    )
    world = World(
        id=world_id,
        schema_id=SCHEMA_ID,
        strategy_label="convergence",
        entities=tuple(entities),
        paths=tuple(paths),
        state_variables=(
            StateVariable(
                "accumulated_effect",
                goal_entity.id,
                0,
                terminology.unit,
            ),
        ),
        arrival_rule=ArrivalRule(),
        constraints=Constraints(
            synchronization_tolerance=rng.randint(0, 2),
            max_start_time=MAX_START_TIME,
            max_actions=path_count,
        ),
        goal=GoalCondition("accumulated_effect", ">=", threshold),
        terminology=terminology,
        irrelevant_facts=tuple(
            f"{entity.name} changes hue every {rng.randint(2, 9)} cycles; "
            "this does not affect transport."
            for entity in irrelevant_entities
        ),
        renderer_variant=rng.randrange(3),
    )
    if not verify(world, plan).succeeds:
        raise GenerationError("constructed_plan_did_not_verify")
    return world, plan


def _make_wrong_source(
    rng: random.Random,
    world_id: str,
    terminology: Terminology,
    path_count: int,
    irrelevant_count: int,
    reserved_names: set[str],
) -> tuple[World, Plan]:
    threshold = rng.randint(6, 10)
    names = _invented_names(
        rng, path_count * 3 + 1 + irrelevant_count, reserved_names
    )
    goal = Entity(f"{world_id}:goal", names[0], "goal", "goal")
    irrelevant_entities = [
        Entity(
            f"{world_id}:irrelevant:{index + 1}",
            names[1 + index],
            f"irrelevant_observer_{index + 1}",
            "irrelevant",
        )
        for index in range(irrelevant_count)
    ]
    entities: list[Entity] = [goal, *irrelevant_entities]
    name_offset = 1 + irrelevant_count
    paths: list[Path] = []
    for index in range(path_count):
        origin = Entity(
            f"{world_id}:origin:{index + 1}",
            names[name_offset + index],
            f"origin_{index + 1}",
            "origin",
        )
        middle = Entity(
            f"{world_id}:middle:{index + 1}",
            names[name_offset + path_count + index],
            f"intermediate_{index + 1}",
            "intermediate",
        )
        entities.extend((origin, middle))
        paths.append(
            Path(
                id=f"{world_id}:path:{index + 1}",
                name=names[name_offset + 2 * path_count + index],
                role=f"route_{index + 1}",
                origin_entity_id=origin.id,
                goal_entity_id=goal.id,
                intermediate_entity_ids=(middle.id,),
                capacity=threshold if index == 0 else rng.randint(2, 5),
                safety_limit=threshold if index == 0 else rng.randint(1, 3),
                transit_delay=rng.randint(1, MAX_TRANSIT_DELAY),
                usable=index == 0,
            )
        )
    world = World(
        id=world_id,
        schema_id="direct-intervention-control-v1",
        strategy_label="direct_intervention",
        entities=tuple(entities),
        paths=tuple(paths),
        state_variables=(
            StateVariable("accumulated_effect", goal.id, 0, terminology.unit),
        ),
        arrival_rule=ArrivalRule(),
        constraints=Constraints(
            synchronization_tolerance=rng.randint(0, 2),
            max_start_time=MAX_START_TIME,
            max_actions=path_count,
        ),
        goal=GoalCondition("accumulated_effect", ">=", threshold),
        terminology=terminology,
        irrelevant_facts=tuple(
            f"{entity.name} oscillates every {index + 3} cycles; "
            "this does not affect transport."
            for index, entity in enumerate(irrelevant_entities)
        ),
        renderer_variant=rng.randrange(3),
    )
    plan = Plan((Action(paths[0].id, threshold, 0),), "wrong_source_gold")
    if not verify(world, plan).succeeds:
        raise GenerationError("wrong_source_not_internally_valid")
    return world, plan


def _mapping(source: World, target: World) -> RoleMapping:
    source_entities = {entity.role: entity.id for entity in source.entities}
    target_entities = {entity.role: entity.id for entity in target.entities}
    source_paths = {path.role: path.id for path in source.paths}
    target_paths = {path.role: path.id for path in target.paths}
    common_entities = sorted(source_entities.keys() & target_entities.keys())
    common_paths = sorted(source_paths.keys() & target_paths.keys())
    return RoleMapping(
        entity_roles={
            source_entities[role]: target_entities[role] for role in common_entities
        },
        path_roles={source_paths[role]: target_paths[role] for role in common_paths},
        predicate_roles={
            source.terminology.intervention_noun: target.terminology.intervention_noun,
            source.terminology.path_noun: target.terminology.path_noun,
            source.terminology.goal_noun: target.terminology.goal_noun,
            source.terminology.action_verb: target.terminology.action_verb,
        },
    )


def _episode_once(
    rng: random.Random,
    episode_seed: int,
    index: int,
    attempt: int,
) -> Episode:
    reserved_names: set[str] = set()
    target_term_index = rng.randrange(len(_TERMINOLOGIES))
    source_choices = [
        index for index in range(len(_TERMINOLOGIES)) if index != target_term_index
    ]
    source_term_index = rng.choice(source_choices)
    episode_id = f"nrtmw-{episode_seed:016x}"

    target, _target_witness = _make_convergence_world(
        rng,
        f"{episode_id}:target",
        _TERMINOLOGIES[target_term_index],
        reserved_names,
    )
    target_solutions = solve(target, max_plans=1)
    if not target_solutions:
        raise GenerationError("target_solver_found_no_solution")
    target_gold = target_solutions[0]

    source, _source_witness = _make_convergence_world(
        rng,
        f"{episode_id}:source",
        _TERMINOLOGIES[source_term_index],
        reserved_names,
        path_count=len(target.paths),
    )
    source_solutions = solve(source, max_plans=1)
    if not source_solutions:
        raise GenerationError("source_solver_found_no_solution")
    source_gold = source_solutions[0]
    mapping = _mapping(source, target)
    literal = literal_source_copy(source_gold, mapping)
    if verify(target, literal).succeeds:
        raise GenerationError("literal_copy_succeeds")

    wrong_source, _wrong_witness = _make_wrong_source(
        rng,
        f"{episode_id}:wrong-source",
        source.terminology,
        len(source.paths),
        len(source.irrelevant_facts),
        reserved_names,
    )
    wrong_solutions = solve(wrong_source, max_plans=1)
    if not wrong_solutions:
        raise GenerationError("wrong_source_solver_found_no_solution")
    wrong_solution = wrong_solutions[0]
    options, approved = build_answer_options(
        target=target,
        target_gold=target_gold,
        source_solution=source_gold,
        mapping=mapping,
        correct_position=index % 6,
    )
    if len(approved) != 1:
        raise GenerationError("ambiguous_options")
    for option in options:
        rendered = render_plan(target, option.plan)
        if (
            parse_plan(target, rendered).normalized().actions
            != option.plan.normalized().actions
        ):
            raise GenerationError("plan_render_roundtrip_failed")

    source_vocab = {entity.name for entity in source.entities} | {
        path.name for path in source.paths
    }
    target_vocab = {entity.name for entity in target.entities} | {
        path.name for path in target.paths
    }
    if source_vocab & target_vocab:
        raise GenerationError("codebook_overlap")

    literal_result = verify(target, literal)
    metadata = {
        "difficulty": {
            "causal_depth": 2,
            "planning_horizon": target.constraints.max_start_time,
            "path_count": len(target.paths),
            "usable_path_count": sum(path.usable for path in target.paths),
            "mapping_ambiguity": sum(path.usable for path in target.paths) - 1,
            "irrelevant_fact_count": len(target.irrelevant_facts),
            "synchronization_tolerance": target.constraints.synchronization_tolerance,
            "required_total": target.goal.threshold,
        },
        "adaptation": {
            "literal_copy_failure_category": literal_result.failure_category,
            "literal_copy_violation_categories": sorted(
                {violation.category for violation in literal_result.violations}
            ),
        },
        "surface": {
            "source_domain": source.terminology.domain_label,
            "target_domain": target.terminology.domain_label,
            "codebooks_disjoint": True,
        },
    }
    return Episode(
        id=episode_id,
        schema_id=SCHEMA_ID,
        source_world=source,
        source_solution=source_gold,
        wrong_source_world=wrong_source,
        wrong_source_solution=wrong_solution,
        target_world=target,
        role_mapping=mapping,
        target_question=(
            "Which schedule safely reaches the required total while satisfying "
            "all route and synchronization constraints?"
        ),
        options=options,
        approved_answer_indices=approved,
        metadata=metadata,
        provenance=Provenance(
            FORMAT_VERSION,
            GENERATOR_VERSION,
            episode_seed,
            index,
            attempt,
        ),
    )


def generate_dataset(
    count: int,
    seed: int,
    *,
    max_attempts_per_episode: int = 200,
) -> tuple[tuple[Episode, ...], GenerationStats]:
    if count < 1:
        raise ValueError("count must be positive")
    master = random.Random(seed)
    stats = GenerationStats(requested=count)
    episodes: list[Episode] = []
    seen_hashes: set[str] = set()
    while len(episodes) < count:
        index = len(episodes)
        retained = False
        for attempt in range(1, max_attempts_per_episode + 1):
            stats.attempts += 1
            episode_seed = master.getrandbits(63)
            rng = random.Random(episode_seed)
            try:
                episode = _episode_once(rng, episode_seed, index, attempt)
                fingerprint = target_structural_fingerprint(episode)
                if fingerprint in seen_hashes:
                    raise GenerationError("duplicate_symbolic_instance")
            except (GenerationError, DistractorError) as error:
                stats.reject(str(error))
                continue
            seen_hashes.add(fingerprint)
            episodes.append(episode)
            stats.retained += 1
            retained = True
            break
        if not retained:
            raise GenerationError(
                f"could not generate episode {index} after "
                f"{max_attempts_per_episode} attempts"
            )
    return tuple(episodes), stats


def symbolic_fingerprint(episode: Episode) -> str:
    payload = {
        "source": episode.source_world,
        "target": episode.target_world,
        "source_solution": episode.source_solution,
        "options": episode.options,
    }
    serialized = json.dumps(payload, default=lambda obj: obj.__dict__, sort_keys=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def target_structural_fingerprint(episode: Episode) -> str:
    """Hash target mechanics and options while excluding arbitrary codebooks."""

    world = episode.target_world
    path_roles = {path.id: path.role for path in world.paths}
    payload = {
        "schema": world.schema_id,
        "paths": [
            {
                "role": path.role,
                "capacity": path.capacity,
                "safety_limit": path.safety_limit,
                "transit_delay": path.transit_delay,
                "usable": path.usable,
            }
            for path in sorted(world.paths, key=lambda item: item.role)
        ],
        "constraints": {
            "synchronization_tolerance": world.constraints.synchronization_tolerance,
            "max_start_time": world.constraints.max_start_time,
            "max_actions": world.constraints.max_actions,
        },
        "threshold": world.goal.threshold,
        "options": [
            [
                {
                    "path_role": path_roles.get(action.path_id, "unknown"),
                    "magnitude": action.magnitude,
                    "start_time": action.start_time,
                }
                for action in option.plan.normalized().actions
            ]
            for option in episode.options
        ],
    }
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def write_jsonl(
    episodes: Iterable[Episode],
    output: FilePath,
    stats: GenerationStats | None = None,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for episode in episodes:
            handle.write(json.dumps(episode.to_dict(), sort_keys=True) + "\n")
    if stats is not None:
        metadata_path = output.with_suffix(output.suffix + ".meta.json")
        metadata_path.write_text(
            json.dumps(
                {
                    "format_version": FORMAT_VERSION,
                    "generator_version": GENERATOR_VERSION,
                    "generation": stats.to_dict(),
                },
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )


def read_jsonl(path: FilePath) -> tuple[Episode, ...]:
    episodes: list[Episode] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                episodes.append(Episode.from_dict(json.loads(line)))
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"invalid episode at line {line_number}: {error}") from error
    return tuple(episodes)
