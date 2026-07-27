"""Verifier-backed distractors derived from explicit plan transformations."""

from __future__ import annotations

from dataclasses import replace

from .models import (
    Action,
    AnswerOption,
    Plan,
    RoleMapping,
    World,
)
from .verifier import verify


class DistractorError(RuntimeError):
    """Raised when a required failure transformation cannot be verified."""


def literal_source_copy(source_plan: Plan, mapping: RoleMapping) -> Plan:
    actions = tuple(
        Action(
            path_id=mapping.path_roles.get(action.path_id, action.path_id),
            magnitude=action.magnitude,
            start_time=action.start_time,
        )
        for action in source_plan.actions
    )
    return Plan(actions, provenance="literal_source_copy")


def _unsafe_single_path(target: World) -> Plan:
    candidates = [
        path
        for path in target.paths
        if path.usable
        and path.capacity >= target.goal.threshold
        and path.safety_limit < target.goal.threshold
    ]
    if not candidates:
        raise DistractorError("unsafe transformation unavailable")
    return Plan(
        (Action(candidates[0].id, target.goal.threshold, 0),),
        provenance="distractor_unsafe",
    )


def _insufficient(target: World, gold: Plan) -> Plan:
    actions = list(gold.normalized().actions)
    total = sum(action.magnitude for action in actions)
    reduce_by = total - target.goal.threshold + 1
    for index in range(len(actions) - 1, -1, -1):
        removable = actions[index].magnitude - 1
        amount = min(reduce_by, removable)
        actions[index] = replace(actions[index], magnitude=actions[index].magnitude - amount)
        reduce_by -= amount
        if reduce_by == 0:
            break
    if reduce_by:
        actions.pop()
    return Plan(tuple(actions), provenance="distractor_insufficient")


def _desynchronize(target: World, gold: Plan) -> Plan:
    actions = list(gold.normalized().actions)
    paths = target.path_by_id()
    arrivals = [
        action.start_time + paths[action.path_id].transit_delay for action in actions
    ]
    latest = max(arrivals)
    tolerance = target.constraints.synchronization_tolerance
    for index, action in enumerate(actions):
        desired_start = latest + tolerance + 1 - paths[action.path_id].transit_delay
        if 0 <= desired_start <= target.constraints.max_start_time:
            transformed = list(actions)
            transformed[index] = replace(action, start_time=desired_start)
            candidate = Plan(
                tuple(transformed), provenance="distractor_synchronization"
            )
            if verify(target, candidate).failure_category == "synchronization_failure":
                return candidate
    earliest = min(arrivals)
    for index, action in enumerate(actions):
        desired_start = earliest - tolerance - 1 - paths[action.path_id].transit_delay
        if 0 <= desired_start <= target.constraints.max_start_time:
            transformed = list(actions)
            transformed[index] = replace(action, start_time=desired_start)
            candidate = Plan(
                tuple(transformed), provenance="distractor_synchronization"
            )
            if verify(target, candidate).failure_category == "synchronization_failure":
                return candidate
    raise DistractorError("synchronization transformation unavailable")


def _invalid_path(target: World, gold: Plan) -> Plan:
    unavailable = next((path for path in target.paths if not path.usable), None)
    if unavailable is None:
        raise DistractorError("invalid-path transformation unavailable")
    actions = list(gold.normalized().actions)
    actions[0] = replace(actions[0], path_id=unavailable.id)
    return Plan(tuple(actions), provenance="distractor_invalid_path")


def build_answer_options(
    target: World,
    target_gold: Plan,
    source_solution: Plan,
    mapping: RoleMapping,
    correct_position: int,
) -> tuple[tuple[AnswerOption, ...], tuple[int, ...]]:
    candidates = [
        ("correct", target_gold, "success"),
        ("unsafe", _unsafe_single_path(target), "unsafe_magnitude"),
        ("insufficient", _insufficient(target, target_gold), "insufficient_combined_effect"),
        ("timing", _desynchronize(target, target_gold), "synchronization_failure"),
        ("unavailable", _invalid_path(target, target_gold), "invalid_path"),
        (
            "literal_copy",
            literal_source_copy(source_solution, mapping),
            "literal_copy_failure",
        ),
    ]
    if correct_position < 0 or correct_position >= len(candidates):
        raise ValueError("correct_position outside option range")
    correct = candidates.pop(0)
    candidates.insert(correct_position, correct)

    options: list[AnswerOption] = []
    seen_symbolic: set[tuple[tuple[str, int, int], ...]] = set()
    approved: list[int] = []
    for index, (label, plan, intended) in enumerate(candidates):
        result = verify(target, plan)
        key = tuple(
            (action.path_id, action.magnitude, action.start_time)
            for action in plan.normalized().actions
        )
        if key in seen_symbolic:
            raise DistractorError("duplicate option")
        seen_symbolic.add(key)
        if intended == "success" and not result.succeeds:
            raise DistractorError("gold option failed")
        if intended != "success" and result.succeeds:
            raise DistractorError(f"{label} distractor accidentally succeeded")
        if result.failure_category != intended:
            raise DistractorError(
                f"{label} expected {intended}, got {result.failure_category}"
            )
        if result.succeeds:
            approved.append(index)
        options.append(
            AnswerOption(
                id=f"option_{index + 1}",
                plan=plan,
                intended_category=intended,  # type: ignore[arg-type]
                actual_category=result.failure_category,
            )
        )
    return tuple(options), tuple(approved)
