from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from loki_recon.pipeline import run_pipeline


ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_pipeline_produces_canonical_and_rejected_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_pipeline(
                ROOT / "original_inventory.csv",
                ROOT / "original_events.csv",
                ROOT / "original_policy.json",
                output_dir=Path(tmp),
            )

            self.assertEqual(len(result.raw_events), 66)
            self.assertGreaterEqual(len(result.canonical_events), 30)
            self.assertGreaterEqual(len(result.rejected_events), 15)
            self.assertGreaterEqual(result.profile["abnormal_record_count"], 15)
            self.assertTrue((Path(tmp) / "canonical_events.jsonl").exists())
            self.assertTrue((Path(tmp) / "rejected_records.jsonl").exists())
            self.assertTrue((Path(tmp) / "profile.json").exists())

    def test_deterministic_ordering_is_stable(self) -> None:
        result = run_pipeline(
            ROOT / "original_inventory.csv",
            ROOT / "original_events.csv",
            ROOT / "original_policy.json",
            output_dir=None,
        )

        ordering = [event.ordering_key for event in result.canonical_events]
        self.assertEqual(ordering, sorted(ordering))

    def test_preserves_bad_inventory_row(self) -> None:
        result = run_pipeline(
            ROOT / "original_inventory.csv",
            ROOT / "original_events.csv",
            ROOT / "original_policy.json",
            output_dir=None,
        )

        rejected_ids = {record.record_id for record in result.inventory_rejected}
        self.assertIn("bad-001", rejected_ids)


if __name__ == "__main__":
    unittest.main()

