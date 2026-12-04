"""Verify that changes to the deposited role readings fail the offline checker."""
import csv
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experimental/three-openings-sweep/content-analysis/role-order"
SPEC = spec_from_file_location("role_readings", STUDY / "readings.py")
READINGS = module_from_spec(SPEC)
SPEC.loader.exec_module(READINGS)


class FrozenRoleReadings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventory = READINGS.forms()
        with (STUDY / "labels.csv").open(encoding="utf-8", newline="") as source:
            cls.rows = list(csv.DictReader(source))

    def check_modified_votes(self, columns, expected_error):
        first = self.rows[0].copy()
        alternative = "direct" if first["label"] != "direct" else "explanation"
        for column in columns:
            first[column] = alternative
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            with (folder / "labels.csv").open("w", encoding="utf-8", newline="") as dest:
                writer = csv.DictWriter(dest, fieldnames=list(first))
                writer.writeheader()
                writer.writerows([first, *self.rows[1:]])
            with patch.object(READINGS, "HERE", folder), patch.object(READINGS, "forms", return_value=self.inventory), \
                 patch.object(sys, "argv", ["readings.py"]), self.assertRaisesRegex(ValueError, expected_error):
                READINGS.main()

    def test_each_vote_and_the_final_label_must_agree(self):
        for column in ("reader_a", "reader_b", "label"):
            with self.subTest(column=column):
                self.check_modified_votes([column], "disagree for F0001")

    def test_changed_consensus_differs_from_the_frozen_panel(self):
        self.check_modified_votes(["reader_a", "reader_b", "label"], "differ from the deposited panel")
