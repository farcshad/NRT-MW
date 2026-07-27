from __future__ import annotations

import unittest
from dataclasses import replace

from nrt_mw.generation import generate_dataset
from nrt_mw.models import Action, Plan
from nrt_mw.verifier import verify


class VerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.episode = generate_dataset(1, 301)[0][0]
        cls.world = cls.episode.target_world
        cls.gold = cls.episode.options[cls.episode.approved_answer_indices[0]].plan

    def test_gold_succeeds(self) -> None:
        result = verify(self.world, self.gold)
        self.assertTrue(result.succeeds)
        self.assertTrue(result.goal_threshold_reached)
        self.assertEqual("success", result.failure_category)

    def test_all_stored_distractor_categories_are_rederived(self) -> None:
        for index, option in enumerate(self.episode.options):
            with self.subTest(index=index):
                result = verify(self.world, option.plan)
                self.assertEqual(option.actual_category, result.failure_category)
                self.assertEqual(
                    index in self.episode.approved_answer_indices, result.succeeds
                )

    def test_capacity_violation_is_distinguished(self) -> None:
        path = next(path for path in self.world.paths if path.usable)
        plan = Plan((Action(path.id, path.capacity + 1, 0),))
        self.assertEqual("capacity_violation", verify(self.world, plan).failure_category)

    def test_invalid_schedule_is_distinguished(self) -> None:
        path = next(path for path in self.world.paths if path.usable)
        plan = Plan((Action(path.id, 1, -1),))
        self.assertEqual(
            "invalid_action_or_schedule", verify(self.world, plan).failure_category
        )

    def test_reused_path_is_invalid(self) -> None:
        action = self.gold.actions[0]
        plan = Plan((action, replace(action, start_time=action.start_time + 1)))
        self.assertEqual(
            "invalid_action_or_schedule", verify(self.world, plan).failure_category
        )


if __name__ == "__main__":
    unittest.main()
