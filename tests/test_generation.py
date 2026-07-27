from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from nrt_mw.conditions import CONDITIONS, render_condition
from nrt_mw.distractors import literal_source_copy
from nrt_mw.generation import (
    generate_dataset,
    read_jsonl,
    write_jsonl,
)
from nrt_mw.rendering import parse_plan, render_plan
from nrt_mw.solver import solve
from nrt_mw.verifier import verify


class GenerationPropertyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.episodes, cls.stats = generate_dataset(18, 90210)

    def test_solver_plans_pass_and_each_target_is_solvable(self) -> None:
        for episode in self.episodes[:8]:
            plans = solve(episode.target_world, max_plans=12)
            self.assertTrue(plans)
            self.assertTrue(all(verify(episode.target_world, plan).succeeds for plan in plans))

    def test_distractors_fail_and_exactly_one_option_succeeds(self) -> None:
        for episode in self.episodes:
            successes = [
                index
                for index, option in enumerate(episode.options)
                if verify(episode.target_world, option.plan).succeeds
            ]
            self.assertEqual(list(episode.approved_answer_indices), successes)
            self.assertEqual(1, len(successes))
            self.assertEqual("solver", episode.source_solution.provenance)
            self.assertEqual("solver", episode.wrong_source_solution.provenance)
            self.assertEqual(
                "solver",
                episode.options[episode.approved_answer_indices[0]].plan.provenance,
            )

    def test_identical_seed_is_identical(self) -> None:
        left = generate_dataset(5, 41)[0]
        right = generate_dataset(5, 41)[0]
        self.assertEqual(
            [episode.to_dict() for episode in left],
            [episode.to_dict() for episode in right],
        )

    def test_different_seeds_are_meaningfully_different(self) -> None:
        left = generate_dataset(5, 41)[0]
        right = generate_dataset(5, 42)[0]
        self.assertNotEqual(
            [episode.target_world for episode in left],
            [episode.target_world for episode in right],
        )

    def test_codebooks_are_independent(self) -> None:
        for episode in self.episodes:
            source = {entity.name for entity in episode.source_world.entities} | {
                path.name for path in episode.source_world.paths
            }
            target = {entity.name for entity in episode.target_world.entities} | {
                path.name for path in episode.target_world.paths
            }
            self.assertFalse(source & target)
            self.assertNotEqual(
                episode.source_world.terminology.domain_label,
                episode.target_world.terminology.domain_label,
            )

    def test_target_payload_is_identical_across_conditions(self) -> None:
        for episode in self.episodes:
            targets = [
                render_condition(episode, condition)["target"]
                for condition in CONDITIONS
            ]
            self.assertEqual(targets[0], targets[1])
            self.assertEqual(targets[1], targets[2])

    def test_literal_source_copy_fails(self) -> None:
        for episode in self.episodes:
            copied = literal_source_copy(
                episode.source_solution, episode.role_mapping
            )
            result = verify(episode.target_world, copied)
            self.assertFalse(result.succeeds)
            self.assertEqual("literal_copy_failure", result.failure_category)

    def test_serialization_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "items.jsonl"
            write_jsonl(self.episodes, path, self.stats)
            loaded = read_jsonl(path)
            self.assertEqual(
                [episode.to_dict() for episode in self.episodes],
                [episode.to_dict() for episode in loaded],
            )
            metadata = json.loads(
                path.with_suffix(".jsonl.meta.json").read_text(encoding="utf-8")
            )
            self.assertEqual(18, metadata["generation"]["retained"])

    def test_rendered_plans_round_trip_to_symbolic_actions(self) -> None:
        for episode in self.episodes:
            for option in episode.options:
                rendered = render_plan(episode.target_world, option.plan)
                parsed = parse_plan(episode.target_world, rendered)
                self.assertEqual(
                    option.plan.normalized().actions, parsed.normalized().actions
                )


if __name__ == "__main__":
    unittest.main()
