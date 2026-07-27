"""Deterministic, semantics-preserving scientific-prose rendering."""

from __future__ import annotations

import re

from .models import Action, Plan, World

_ACTION_PATTERN = re.compile(
    r"^t=(?P<time>-?\d+): (?P<verb>.+?) (?P<amount>-?\d+) "
    r"(?P<unit>\S+) via (?P<path>.+?) \(arrival t=(?P<arrival>-?\d+)\)$"
)


def _path_fact(world: World, path_id: str) -> str:
    paths = world.path_by_id()
    entities = world.entity_by_id()
    path = paths[path_id]
    origin = entities[path.origin_entity_id].name
    middle = entities[path.intermediate_entity_ids[0]].name
    availability = "available" if path.usable else "unavailable"
    return (
        f"{path.name} runs from {origin} through {middle} to "
        f"{entities[path.goal_entity_id].name}; it is {availability}, carries at "
        f"most {path.capacity} {world.terminology.unit}, has an intermediate "
        f"safety limit of {path.safety_limit}, and takes {path.transit_delay} "
        "time steps."
    )


def render_world(world: World, *, include_question: bool = True) -> str:
    """Render all executable facts; no real-world knowledge is required."""

    term = world.terminology
    goal_name = next(entity.name for entity in world.entities if entity.kind == "goal")
    introductions = (
        f"In {term.domain_label}, a {term.intervention_noun} can travel along "
        f"each {term.path_noun} toward the {term.goal_noun} {goal_name}.",
        f"Consider {term.domain_label}. Researchers can {term.action_verb} a "
        f"{term.intervention_noun} through any available {term.path_noun} toward "
        f"{term.goal_noun} {goal_name}.",
        f"The mechanism in {term.domain_label} transports a "
        f"{term.intervention_noun} through available {term.path_noun}s to "
        f"{term.goal_noun} {goal_name}.",
    )
    paragraphs = [introductions[world.renderer_variant % len(introductions)]]
    paragraphs.append(
        f"An action started at time t arrives after that route's stated delay. "
        f"Effects add only when every selected arrival lies within "
        f"{world.constraints.synchronization_tolerance} time step(s) of every "
        f"other selected arrival. The combined effect must be at least "
        f"{world.goal.threshold} {term.unit}. A schedule may start actions only "
        f"from time 0 through time {world.constraints.max_start_time}, may use "
        "each route at most once, and must obey both capacity and intermediate "
        "safety limits. Unavailable routes cannot be used."
    )
    path_ids = [path.id for path in world.paths]
    if world.renderer_variant % 2:
        path_ids.reverse()
    paragraphs.extend(_path_fact(world, path_id) for path_id in path_ids)
    paragraphs.extend(world.irrelevant_facts)
    if include_question:
        paragraphs.append(
            "Which proposed schedule satisfies every rule and causes the required "
            "effect at the destination?"
        )
    return "\n\n".join(paragraphs)


def render_plan(world: World, plan: Plan) -> str:
    """Render a plan in a deterministic human-readable and parseable form."""

    paths = world.path_by_id()
    lines: list[str] = []
    for action in plan.normalized().actions:
        path = paths.get(action.path_id)
        path_name = path.name if path is not None else action.path_id
        delay = path.transit_delay if path is not None else 0
        lines.append(
            f"t={action.start_time}: {world.terminology.action_verb} "
            f"{action.magnitude} {world.terminology.unit} via {path_name} "
            f"(arrival t={action.start_time + delay})"
        )
    return "\n".join(lines)


def parse_plan(world: World, text: str) -> Plan:
    """Parse text produced by :func:`render_plan` back to canonical actions."""

    path_by_name = {path.name: path for path in world.paths}
    actions: list[Action] = []
    for line in text.splitlines():
        match = _ACTION_PATTERN.match(line)
        if not match:
            raise ValueError(f"unparseable plan line: {line!r}")
        path = path_by_name.get(match.group("path"))
        if path is None:
            raise ValueError(f"unknown rendered path: {match.group('path')}")
        start = int(match.group("time"))
        magnitude = int(match.group("amount"))
        stated_arrival = int(match.group("arrival"))
        if stated_arrival != start + path.transit_delay:
            raise ValueError("rendered arrival does not match symbolic delay")
        if match.group("verb") != world.terminology.action_verb:
            raise ValueError("rendered action verb does not match world terminology")
        if match.group("unit") != world.terminology.unit:
            raise ValueError("rendered unit does not match world terminology")
        actions.append(Action(path.id, magnitude, start))
    return Plan(tuple(actions), provenance="parsed")


def render_source_context(world: World, solution: Plan) -> str:
    return (
        "Solved source problem:\n\n"
        + render_world(world)
        + "\n\nSuccessful source schedule:\n"
        + render_plan(world, solution)
    )
