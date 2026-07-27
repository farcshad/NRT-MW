"""Deterministic bounded solver for convergence worlds."""

from __future__ import annotations

from itertools import combinations, product

from .models import Action, Plan, World
from .verifier import verify


def solve(world: World, max_plans: int = 256) -> tuple[Plan, ...]:
    """Return a canonical lexicographically ordered subset of valid plans.

    Search is exact within the world's integer bounds, but collection stops after
    ``max_plans`` valid plans. This avoids materializing large families that
    differ only in harmless oversupply or global time shift. Path subsets,
    magnitudes, and start times are traversed in deterministic increasing order.
    """

    if max_plans <= 0:
        return ()
    paths = tuple(sorted((p for p in world.paths if p.usable), key=lambda p: p.id))
    found: list[Plan] = []
    max_actions = min(world.constraints.max_actions, len(paths))
    for count in range(1, max_actions + 1):
        for selected in combinations(paths, count):
            magnitude_ranges = [range(1, min(p.capacity, p.safety_limit) + 1) for p in selected]
            for magnitudes in product(*magnitude_ranges):
                if sum(magnitudes) < world.goal.threshold:
                    continue
                time_ranges = [
                    range(world.constraints.max_start_time + 1) for _ in selected
                ]
                for starts in product(*time_ranges):
                    plan = Plan(
                        tuple(
                            Action(path.id, magnitude, start)
                            for path, magnitude, start in zip(
                                selected, magnitudes, starts, strict=True
                            )
                        ),
                        provenance="solver",
                    )
                    if verify(world, plan).succeeds:
                        found.append(plan)
                        if len(found) >= max_plans:
                            return tuple(found)
    return tuple(found)
