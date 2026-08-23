from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sleep_kit.config import profile_from_mapping
from sleep_kit.discovery import discover_records
from sleep_kit.errors import PairingError


def _profile():
    return profile_from_mapping(
        {
            "schema_version": 1,
            "name": "pair_test",
            "validation_status": "core-tested",
            "signal": {"reader": "npz", "glob": "**/*.npz"},
            "annotation": {
                "reader": "epoch_text",
                "glob": "**/*.stages.txt",
                "stage_map": {"0": 0},
            },
            "pairing": {
                "psg_regex": r"^(?P<record_id>S[0-9]+R[0-9]+)\.npz$",
                "annotation_regex": r"^(?P<record_id>S[0-9]+R[0-9]+)\.stages\.txt$",
                "subject_regex": r"^(?P<subject_id>S[0-9]+)",
            },
            "channels": [{"name": "EEG", "kind": "eeg", "sources": ["EEG"]}],
        }
    )


class DiscoveryTests(unittest.TestCase):
    def test_pairing_and_subject_group(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("S01R1.npz", "S01R2.npz", "S02R1.npz"):
                (root / name).touch()
            for name in ("S01R1.stages.txt", "S01R2.stages.txt"):
                (root / name).touch()
            report = discover_records(_profile(), root)
            self.assertEqual([item.record_id for item in report.records], ["S01R1", "S01R2"])
            self.assertEqual({item.subject_id for item in report.records}, {"S01"})
            self.assertEqual(report.unmatched_signals, ["S02R1.npz"])

    def test_duplicate_record_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a").mkdir()
            (root / "b").mkdir()
            (root / "a" / "S01R1.npz").touch()
            (root / "b" / "S01R1.npz").touch()
            (root / "S01R1.stages.txt").touch()
            with self.assertRaises(PairingError):
                discover_records(_profile(), root)


if __name__ == "__main__":
    unittest.main()
