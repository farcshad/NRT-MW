"""Typed canonical representation for NRT-MW convergence episodes."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

FORMAT_VERSION = "nrt-mw-episode-v1"
GENERATOR_VERSION = "0.1.0"

FailureCategory = Literal[
    "success",
    "insufficient_combined_effect",
    "unsafe_magnitude",
    "capacity_violation",
    "synchronization_failure",
    "invalid_path",
    "invalid_action_or_schedule",
    "literal_copy_failure",
]


@dataclass(frozen=True)
class Entity:
    id: str
    name: str
    role: str
    kind: Literal["origin", "intermediate", "goal", "irrelevant"]


@dataclass(frozen=True)
class Path:
    id: str
    name: str
    role: str
    origin_entity_id: str
    goal_entity_id: str
    intermediate_entity_ids: tuple[str, ...]
    capacity: int
    safety_limit: int
    transit_delay: int
    usable: bool = True


@dataclass(frozen=True)
class StateVariable:
    name: str
    entity_id: str
    initial_value: int
    unit: str


@dataclass(frozen=True)
class ArrivalRule:
    aggregation: Literal["sum"] = "sum"
    time_rule: Literal["start_plus_delay"] = "start_plus_delay"


@dataclass(frozen=True)
class Constraints:
    synchronization_tolerance: int
    max_start_time: int
    max_actions: int
    one_action_per_path: bool = True


@dataclass(frozen=True)
class GoalCondition:
    state_variable: str
    operator: Literal[">="]
    threshold: int


@dataclass(frozen=True)
class Terminology:
    domain_label: str
    intervention_noun: str
    path_noun: str
    goal_noun: str
    unit: str
    action_verb: str
    arrival_verb: str


@dataclass(frozen=True)
class Action:
    path_id: str
    magnitude: int
    start_time: int


@dataclass(frozen=True)
class Arrival:
    path_id: str
    magnitude: int
    arrival_time: int


@dataclass(frozen=True)
class Plan:
    actions: tuple[Action, ...]
    provenance: str = "candidate"

    def normalized(self) -> "Plan":
        return Plan(
            tuple(sorted(self.actions, key=lambda a: (a.path_id, a.start_time, a.magnitude))),
            self.provenance,
        )


@dataclass(frozen=True)
class Violation:
    category: FailureCategory
    message: str
    action_index: int | None = None
    path_id: str | None = None


@dataclass(frozen=True)
class VerificationResult:
    succeeds: bool
    goal_threshold_reached: bool
    total_effect: int
    arrivals: tuple[Arrival, ...]
    violations: tuple[Violation, ...]
    failure_category: FailureCategory


@dataclass(frozen=True)
class World:
    id: str
    schema_id: str
    strategy_label: Literal["convergence", "direct_intervention"]
    entities: tuple[Entity, ...]
    paths: tuple[Path, ...]
    state_variables: tuple[StateVariable, ...]
    arrival_rule: ArrivalRule
    constraints: Constraints
    goal: GoalCondition
    terminology: Terminology
    irrelevant_facts: tuple[str, ...] = ()
    renderer_variant: int = 0

    def path_by_id(self) -> dict[str, Path]:
        return {path.id: path for path in self.paths}

    def entity_by_id(self) -> dict[str, Entity]:
        return {entity.id: entity for entity in self.entities}


@dataclass(frozen=True)
class RoleMapping:
    entity_roles: dict[str, str]
    path_roles: dict[str, str]
    predicate_roles: dict[str, str]


@dataclass(frozen=True)
class AnswerOption:
    id: str
    plan: Plan
    intended_category: FailureCategory
    actual_category: FailureCategory


@dataclass(frozen=True)
class Provenance:
    format_version: str
    generator_version: str
    seed: int
    episode_index: int
    generation_attempt: int


@dataclass(frozen=True)
class Episode:
    id: str
    schema_id: str
    source_world: World
    source_solution: Plan
    wrong_source_world: World
    wrong_source_solution: Plan
    target_world: World
    role_mapping: RoleMapping
    target_question: str
    options: tuple[AnswerOption, ...]
    approved_answer_indices: tuple[int, ...]
    metadata: dict[str, Any]
    provenance: Provenance

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Episode":
        return cls(
            id=data["id"],
            schema_id=data["schema_id"],
            source_world=_world_from_dict(data["source_world"]),
            source_solution=_plan_from_dict(data["source_solution"]),
            wrong_source_world=_world_from_dict(data["wrong_source_world"]),
            wrong_source_solution=_plan_from_dict(data["wrong_source_solution"]),
            target_world=_world_from_dict(data["target_world"]),
            role_mapping=RoleMapping(**data["role_mapping"]),
            target_question=data["target_question"],
            options=tuple(
                AnswerOption(
                    id=option["id"],
                    plan=_plan_from_dict(option["plan"]),
                    intended_category=option["intended_category"],
                    actual_category=option["actual_category"],
                )
                for option in data["options"]
            ),
            approved_answer_indices=tuple(data["approved_answer_indices"]),
            metadata=data["metadata"],
            provenance=Provenance(**data["provenance"]),
        )


def _plan_from_dict(data: dict[str, Any]) -> Plan:
    return Plan(
        actions=tuple(Action(**action) for action in data["actions"]),
        provenance=data.get("provenance", "candidate"),
    )


def _world_from_dict(data: dict[str, Any]) -> World:
    return World(
        id=data["id"],
        schema_id=data["schema_id"],
        strategy_label=data["strategy_label"],
        entities=tuple(Entity(**entity) for entity in data["entities"]),
        paths=tuple(
            Path(
                **{
                    **path,
                    "intermediate_entity_ids": tuple(path["intermediate_entity_ids"]),
                }
            )
            for path in data["paths"]
        ),
        state_variables=tuple(
            StateVariable(**state) for state in data["state_variables"]
        ),
        arrival_rule=ArrivalRule(**data["arrival_rule"]),
        constraints=Constraints(**data["constraints"]),
        goal=GoalCondition(**data["goal"]),
        terminology=Terminology(**data["terminology"]),
        irrelevant_facts=tuple(data.get("irrelevant_facts", ())),
        renderer_variant=data.get("renderer_variant", 0),
    )
