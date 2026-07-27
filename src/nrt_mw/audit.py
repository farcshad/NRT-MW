"""Dataset-level scientific and structural audits."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .conditions import CONDITIONS, render_condition
from .distractors import literal_source_copy
from .generation import read_jsonl, target_structural_fingerprint
from .models import Episode, FORMAT_VERSION
from .verifier import verify


@dataclass
class AuditReport:
    total_episode_count: int
    ok: bool = True
    errors: list[str] = field(default_factory=list)
    verifier_failures: int = 0
    ambiguous_options: int = 0
    answer_position_distribution: dict[str, int] = field(default_factory=dict)
    schema_distribution: dict[str, int] = field(default_factory=dict)
    parameter_distributions: dict[str, dict[str, int]] = field(default_factory=dict)
    distractor_failure_distribution: dict[str, int] = field(default_factory=dict)
    duplicate_symbolic_instances: int = 0
    source_target_vocabulary_overlap: dict[str, Any] = field(default_factory=dict)
    literal_source_copy_success_percentage: float = 0.0
    paired_condition_target_equality_failures: int = 0
    generation_rejection_statistics: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def audit_episodes(
    episodes: Iterable[Episode],
    *,
    generation_metadata: dict[str, Any] | None = None,
) -> AuditReport:
    items = tuple(episodes)
    report = AuditReport(total_episode_count=len(items))
    positions: Counter[str] = Counter()
    schemas: Counter[str] = Counter()
    thresholds: Counter[str] = Counter()
    path_counts: Counter[str] = Counter()
    tolerances: Counter[str] = Counter()
    capacities: Counter[str] = Counter()
    safety_limits: Counter[str] = Counter()
    transit_delays: Counter[str] = Counter()
    usable_counts: Counter[str] = Counter()
    irrelevant_counts: Counter[str] = Counter()
    renderer_variants: Counter[str] = Counter()
    distractors: Counter[str] = Counter()
    target_hashes: Counter[str] = Counter()
    literal_successes = 0
    overlap_episodes = 0
    overlap_tokens: Counter[str] = Counter()

    for episode in items:
        schemas[episode.schema_id] += 1
        thresholds[str(episode.target_world.goal.threshold)] += 1
        path_counts[str(len(episode.target_world.paths))] += 1
        tolerances[
            str(episode.target_world.constraints.synchronization_tolerance)
        ] += 1
        target_hashes[target_structural_fingerprint(episode)] += 1
        usable_counts[str(sum(path.usable for path in episode.target_world.paths))] += 1
        irrelevant_counts[str(len(episode.target_world.irrelevant_facts))] += 1
        renderer_variants[str(episode.target_world.renderer_variant)] += 1
        for path in episode.target_world.paths:
            capacities[str(path.capacity)] += 1
            safety_limits[str(path.safety_limit)] += 1
            transit_delays[str(path.transit_delay)] += 1

        if episode.provenance.format_version != FORMAT_VERSION:
            report.errors.append(f"{episode.id}: unsupported format version")
        if episode.source_solution.provenance != "solver":
            report.errors.append(f"{episode.id}: source gold did not come from solver")
        if episode.wrong_source_solution.provenance != "solver":
            report.errors.append(
                f"{episode.id}: wrong-source gold did not come from solver"
            )
        if not verify(episode.source_world, episode.source_solution).succeeds:
            report.verifier_failures += 1
            report.errors.append(f"{episode.id}: source solution fails verification")
        if not verify(
            episode.wrong_source_world, episode.wrong_source_solution
        ).succeeds:
            report.verifier_failures += 1
            report.errors.append(f"{episode.id}: wrong source is not internally valid")

        verified_indices: list[int] = []
        for index, option in enumerate(episode.options):
            result = verify(episode.target_world, option.plan)
            if result.succeeds:
                verified_indices.append(index)
                if option.plan.provenance != "solver":
                    report.errors.append(
                        f"{episode.id}: target gold did not come from solver"
                    )
            else:
                distractors[result.failure_category] += 1
            if result.failure_category != option.actual_category:
                report.verifier_failures += 1
                report.errors.append(
                    f"{episode.id}: option {index} stored category "
                    f"{option.actual_category}, verifier found {result.failure_category}"
                )
        if tuple(verified_indices) != episode.approved_answer_indices:
            report.ambiguous_options += 1
            report.errors.append(
                f"{episode.id}: approved indices {episode.approved_answer_indices} "
                f"do not match verified indices {tuple(verified_indices)}"
            )
        if len(verified_indices) != 1:
            report.ambiguous_options += 1
            report.errors.append(
                f"{episode.id}: expected exactly one correct option, found "
                f"{len(verified_indices)}"
            )
        else:
            positions[str(verified_indices[0])] += 1

        literal = literal_source_copy(
            episode.source_solution, episode.role_mapping
        )
        if verify(episode.target_world, literal).succeeds:
            literal_successes += 1
            report.errors.append(f"{episode.id}: literal source-plan copy succeeds")

        source_vocab = {entity.name for entity in episode.source_world.entities} | {
            path.name for path in episode.source_world.paths
        }
        target_vocab = {entity.name for entity in episode.target_world.entities} | {
            path.name for path in episode.target_world.paths
        }
        overlap = source_vocab & target_vocab
        if overlap:
            overlap_episodes += 1
            overlap_tokens.update(overlap)
            report.errors.append(
                f"{episode.id}: source-target codebooks overlap: {sorted(overlap)}"
            )

        targets = [
            render_condition(episode, condition)["target"] for condition in CONDITIONS
        ]
        if not (targets[0] == targets[1] == targets[2]):
            report.paired_condition_target_equality_failures += 1
            report.errors.append(f"{episode.id}: target differs across conditions")

    report.answer_position_distribution = dict(sorted(positions.items()))
    report.schema_distribution = dict(sorted(schemas.items()))
    report.parameter_distributions = {
        "required_total": dict(sorted(thresholds.items())),
        "path_count": dict(sorted(path_counts.items())),
        "synchronization_tolerance": dict(sorted(tolerances.items())),
        "path_capacity": dict(sorted(capacities.items())),
        "intermediate_safety_limit": dict(sorted(safety_limits.items())),
        "transit_delay": dict(sorted(transit_delays.items())),
        "usable_path_count": dict(sorted(usable_counts.items())),
        "irrelevant_fact_count": dict(sorted(irrelevant_counts.items())),
        "renderer_variant": dict(sorted(renderer_variants.items())),
    }
    report.distractor_failure_distribution = dict(sorted(distractors.items()))
    report.duplicate_symbolic_instances = sum(
        count - 1 for count in target_hashes.values() if count > 1
    )
    if report.duplicate_symbolic_instances:
        report.errors.append(
            f"found {report.duplicate_symbolic_instances} duplicate target instances"
        )
    report.source_target_vocabulary_overlap = {
        "episodes_with_overlap": overlap_episodes,
        "overlapping_tokens": dict(sorted(overlap_tokens.items())),
    }
    report.literal_source_copy_success_percentage = (
        100.0 * literal_successes / len(items) if items else 0.0
    )
    report.generation_rejection_statistics = generation_metadata

    if len(items) >= 6:
        balanced_counts = [positions.get(str(index), 0) for index in range(6)]
        if max(balanced_counts) - min(balanced_counts) > 1:
            report.errors.append(
                "correct answer positions are not balanced within one item"
            )
    if not items:
        report.errors.append("dataset is empty")
    report.ok = not report.errors
    return report


def audit_file(path: Path) -> AuditReport:
    episodes = read_jsonl(path)
    metadata_path = path.with_suffix(path.suffix + ".meta.json")
    generation_metadata = None
    if metadata_path.exists():
        generation_metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        ).get("generation")
    return audit_episodes(episodes, generation_metadata=generation_metadata)
