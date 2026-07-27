"""Exact verifier for symbolic intervention plans."""

from __future__ import annotations

from .models import (
    Arrival,
    FailureCategory,
    Plan,
    VerificationResult,
    Violation,
    World,
)

_FAILURE_PRIORITY: tuple[FailureCategory, ...] = (
    "invalid_action_or_schedule",
    "invalid_path",
    "capacity_violation",
    "unsafe_magnitude",
    "synchronization_failure",
    "insufficient_combined_effect",
)


def verify(world: World, plan: Plan) -> VerificationResult:
    """Verify a plan without inference or language-model judgment.

    All selected actions must be valid, safe, and mutually synchronized. Effects
    are summed only after those constraints pass. A failed plan marked as a
    literal source copy receives the special top-level literal-copy category,
    while its concrete causes remain available in ``violations``.
    """

    violations: list[Violation] = []
    arrivals: list[Arrival] = []
    path_index = world.path_by_id()
    seen_paths: set[str] = set()

    if not plan.actions:
        violations.append(
            Violation("invalid_action_or_schedule", "A plan must contain an action.")
        )
    if len(plan.actions) > world.constraints.max_actions:
        violations.append(
            Violation(
                "invalid_action_or_schedule",
                f"Plan contains more than {world.constraints.max_actions} actions.",
            )
        )

    for index, action in enumerate(plan.actions):
        path = path_index.get(action.path_id)
        if path is None:
            violations.append(
                Violation(
                    "invalid_path",
                    "The selected path does not exist.",
                    index,
                    action.path_id,
                )
            )
            continue
        if not path.usable:
            violations.append(
                Violation(
                    "invalid_path",
                    "The selected path is unavailable.",
                    index,
                    path.id,
                )
            )
        if action.magnitude <= 0 or action.start_time < 0:
            violations.append(
                Violation(
                    "invalid_action_or_schedule",
                    "Magnitudes must be positive and start times nonnegative.",
                    index,
                    path.id,
                )
            )
        if action.start_time > world.constraints.max_start_time:
            violations.append(
                Violation(
                    "invalid_action_or_schedule",
                    "The start time exceeds the scheduling horizon.",
                    index,
                    path.id,
                )
            )
        if world.constraints.one_action_per_path and path.id in seen_paths:
            violations.append(
                Violation(
                    "invalid_action_or_schedule",
                    "A path may be used at most once.",
                    index,
                    path.id,
                )
            )
        seen_paths.add(path.id)
        if action.magnitude > path.capacity:
            violations.append(
                Violation(
                    "capacity_violation",
                    "The action exceeds the path capacity.",
                    index,
                    path.id,
                )
            )
        if action.magnitude > path.safety_limit:
            violations.append(
                Violation(
                    "unsafe_magnitude",
                    "The action exceeds an intermediate safety limit.",
                    index,
                    path.id,
                )
            )
        if action.magnitude > 0 and action.start_time >= 0:
            arrivals.append(
                Arrival(
                    path_id=path.id,
                    magnitude=action.magnitude,
                    arrival_time=action.start_time + path.transit_delay,
                )
            )

    total_effect = sum(arrival.magnitude for arrival in arrivals)
    threshold_reached = total_effect >= world.goal.threshold
    if arrivals:
        spread = max(a.arrival_time for a in arrivals) - min(
            a.arrival_time for a in arrivals
        )
        if spread > world.constraints.synchronization_tolerance:
            violations.append(
                Violation(
                    "synchronization_failure",
                    "Arrivals fall outside the synchronization window.",
                )
            )
    if not threshold_reached:
        violations.append(
            Violation(
                "insufficient_combined_effect",
                "Combined effect does not reach the goal threshold.",
            )
        )

    succeeds = not violations and threshold_reached
    if succeeds:
        category: FailureCategory = "success"
    elif plan.provenance == "literal_source_copy":
        category = "literal_copy_failure"
    else:
        present = {violation.category for violation in violations}
        category = next(item for item in _FAILURE_PRIORITY if item in present)

    return VerificationResult(
        succeeds=succeeds,
        goal_threshold_reached=threshold_reached,
        total_effect=total_effect,
        arrivals=tuple(arrivals),
        violations=tuple(violations),
        failure_category=category,
    )
