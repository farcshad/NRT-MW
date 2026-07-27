from __future__ import annotations

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from nrt_mw.audit import audit_episodes, audit_file
from nrt_mw.cli import main
from nrt_mw.generation import generate_dataset, read_jsonl, write_jsonl


class AuditAndIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.episodes, cls.stats = generate_dataset(100, 42)

    def test_one_hundred_episode_integration_audit(self) -> None:
        report = audit_episodes(
            self.episodes, generation_metadata=self.stats.to_dict()
        )
        self.assertTrue(report.ok, report.errors)
        self.assertEqual(100, report.total_episode_count)
        self.assertEqual(0, report.verifier_failures)
        self.assertEqual(0, report.ambiguous_options)
        self.assertEqual(0.0, report.literal_source_copy_success_percentage)
        self.assertEqual(0, report.paired_condition_target_equality_failures)
        counts = list(report.answer_position_distribution.values())
        self.assertEqual(6, len(counts))
        self.assertLessEqual(max(counts) - min(counts), 1)
        self.assertGreaterEqual(
            len(report.parameter_distributions["irrelevant_fact_count"]), 2
        )

    def test_audit_detects_corrupted_approved_answer(self) -> None:
        episode = self.episodes[0]
        corrupted = replace(episode, approved_answer_indices=(5,))
        report = audit_episodes((corrupted,))
        self.assertFalse(report.ok)
        self.assertGreater(report.ambiguous_options, 0)

    def test_cli_generate_audit_and_render(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "sample.jsonl"
            rendered = root / "rendered"
            self.assertEqual(
                0,
                main(
                    [
                        "generate",
                        "--schema",
                        "convergence",
                        "--count",
                        "6",
                        "--seed",
                        "7",
                        "--output",
                        str(dataset),
                    ]
                ),
            )
            self.assertEqual(6, len(read_jsonl(dataset)))
            self.assertEqual(0, main(["audit", str(dataset)]))
            self.assertEqual(
                0,
                main(
                    [
                        "render",
                        str(dataset),
                        "--condition",
                        "valid_source",
                        "--output",
                        str(rendered),
                    ]
                ),
            )
            output = rendered / "valid_source.jsonl"
            records = [
                json.loads(line)
                for line in output.read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(6, len(records))
            self.assertTrue(all(record["source_context"] for record in records))

    def test_audit_file_reads_generation_rejections(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "items.jsonl"
            write_jsonl(self.episodes[:3], path, self.stats)
            report = audit_file(path)
            self.assertIsNotNone(report.generation_rejection_statistics)


if __name__ == "__main__":
    unittest.main()
