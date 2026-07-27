"""Paired experimental-condition construction."""

from __future__ import annotations

from typing import Any, Literal

from .models import Episode
from .rendering import render_plan, render_source_context, render_world

Condition = Literal[
    "target_only",
    "valid_source",
    "surface_similar_wrong_source",
]
CONDITIONS: tuple[Condition, ...] = (
    "target_only",
    "valid_source",
    "surface_similar_wrong_source",
)


def target_payload(episode: Episode) -> dict[str, Any]:
    """The immutable target payload shared byte-for-byte across conditions."""

    return {
        "target_text": render_world(episode.target_world),
        "target_question": episode.target_question,
        "options": [
            {
                "id": option.id,
                "text": render_plan(episode.target_world, option.plan),
            }
            for option in episode.options
        ],
        "approved_answer_indices": list(episode.approved_answer_indices),
    }


def render_condition(episode: Episode, condition: Condition) -> dict[str, Any]:
    if condition not in CONDITIONS:
        raise ValueError(f"unsupported condition: {condition}")
    source_context: str | None
    if condition == "target_only":
        source_context = None
    elif condition == "valid_source":
        source_context = render_source_context(
            episode.source_world, episode.source_solution
        )
    else:
        source_context = render_source_context(
            episode.wrong_source_world, episode.wrong_source_solution
        )
    return {
        "episode_id": episode.id,
        "condition": condition,
        "source_context": source_context,
        "target": target_payload(episode),
        "provenance": {
            "format_version": episode.provenance.format_version,
            "generator_version": episode.provenance.generator_version,
            "seed": episode.provenance.seed,
        },
    }
