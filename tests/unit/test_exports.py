"""T2: adapter conformance with an explicitly unattempted independent group."""

from pathlib import Path
import tempfile
import unittest

from research_contracts import validate
from evaluation_lab import score
from evaluation_lab.reporting import export_scorecard
from examples.known_answers import build


class ExportTests(unittest.TestCase):
    def test_fnd01_units_exclude_unattempted_groups_without_dropping_tasks(self):
        bundle, _ = build()
        scored = score(bundle)
        with tempfile.TemporaryDirectory() as name:
            results = export_scorecard(scored, name)
            result = results[0]
            self.assertEqual(result["scheduled_count"], 13)
            self.assertEqual(result["attempted_count"], 12)
            self.assertEqual(result["unattempted_count"], 1)
            self.assertEqual(result["independent_unit_count"], 12)
            self.assertEqual(result["estimate"]["value"], 4 / 13)
            self.assertEqual(validate(result, "result", root=Path(name)), [])
