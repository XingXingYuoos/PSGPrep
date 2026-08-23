from __future__ import annotations

import copy
import re
import tempfile
import unittest
from pathlib import Path

from sleep_kit.config import (
    list_builtin_profiles,
    load_profile,
    profile_digest,
    profile_from_mapping,
)
from sleep_kit.errors import ConfigurationError


class ProfileTests(unittest.TestCase):
    def test_all_builtin_profiles_load(self) -> None:
        names = list_builtin_profiles()
        self.assertEqual(len(names), 22)
        for name in names:
            profile = load_profile(name)
            self.assertEqual(profile.name, name)
            self.assertEqual(len(profile_digest(profile)), 64)

    def test_example_profile_loads(self) -> None:
        path = Path(__file__).parents[1] / "examples" / "custom_dataset.yaml"
        profile = load_profile(path)
        self.assertEqual(profile.name, "custom_npz_example")
        self.assertEqual(profile.validation_status, "core-tested")

    def test_missing_profile_path_is_reported_as_a_path(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "missing.yaml"
            with self.assertRaisesRegex(ConfigurationError, "file not found"):
                load_profile(missing)

    def test_regex_requires_named_record_id(self) -> None:
        base = {
            "schema_version": 1,
            "name": "invalid",
            "signal": {"reader": "npz", "glob": "*.npz"},
            "annotation": {
                "reader": "epoch_text",
                "glob": "*.txt",
                "stage_map": {"0": 0},
            },
            "pairing": {
                "psg_regex": r"(.*)\.npz$",
                "annotation_regex": r"(?P<record_id>.*)\.txt$",
            },
            "channels": [{"name": "EEG", "kind": "eeg", "sources": ["EEG"]}],
        }
        with self.assertRaises(ConfigurationError):
            profile_from_mapping(base)

    def test_absolute_glob_is_rejected(self) -> None:
        data = {
            "schema_version": 1,
            "name": "invalid_path",
            "signal": {"reader": "npz", "glob": "/private/*.npz"},
            "annotation": {
                "reader": "epoch_text",
                "glob": "*.txt",
                "stage_map": {"0": 0},
            },
            "pairing": {
                "psg_regex": r"(?P<record_id>.+)\.npz$",
                "annotation_regex": r"(?P<record_id>.+)\.txt$",
            },
            "channels": [{"name": "EEG", "kind": "eeg", "sources": ["EEG"]}],
        }
        with self.assertRaises(ConfigurationError):
            profile_from_mapping(data)

    def test_profile_digest_changes_with_scientific_setting(self) -> None:
        path = Path(__file__).parents[1] / "examples" / "custom_dataset.yaml"
        profile = load_profile(path)
        data = {
            "schema_version": profile.schema_version,
            "name": profile.name,
            "display_name": profile.display_name,
            "description": profile.description,
            "validation_status": profile.validation_status,
            "signal": {"reader": "npz", "glob": "**/*.npz"},
            "annotation": {
                "reader": "epoch_text",
                "glob": "**/*.stages.txt",
                "stage_map": {"0": 0, "1": 1, "2": 2},
            },
            "pairing": {
                "psg_regex": r"^(?P<record_id>.+)\.npz$",
                "annotation_regex": r"^(?P<record_id>.+)\.stages\.txt$",
            },
            "channels": [{"name": "EEG", "kind": "eeg", "sources": ["EEG"]}],
            "processing": {"target_sfreq": 50},
        }
        changed = profile_from_mapping(copy.deepcopy(data))
        self.assertNotEqual(profile_digest(profile), profile_digest(changed))

    def test_visit_names_map_to_participant_ids(self) -> None:
        cases = {
            "abc": ("abc-month09-900001", "900001"),
            "homepap": ("homepap-lab-full-1600001", "1600001"),
            "ccshs": ("ccshs-trec-1800001", "1800001"),
            "cfs": ("cfs-visit5-800002", "800002"),
            "sof": ("sof-visit-8-00004", "00004"),
        }
        for profile_name, (record_id, expected) in cases.items():
            profile = load_profile(profile_name)
            match = re.search(profile.pairing.subject_regex, record_id)
            self.assertIsNotNone(match)
            self.assertEqual(match.group("subject_id"), expected)

    def test_invalid_processing_bounds_are_rejected(self) -> None:
        base = {
            "schema_version": 1,
            "name": "invalid_processing",
            "signal": {"reader": "npz", "glob": "*.npz"},
            "annotation": {
                "reader": "epoch_text",
                "glob": "*.txt",
                "stage_map": {"0": 0},
            },
            "pairing": {
                "psg_regex": r"(?P<record_id>.+)\.npz$",
                "annotation_regex": r"(?P<record_id>.+)\.txt$",
            },
            "channels": [{"name": "EEG", "kind": "eeg", "sources": ["EEG"]}],
        }
        cases = (
            ({"line_frequency": 0}, "line_frequency"),
            ({"min_epochs": 0}, "min_epochs"),
            ({"min_distinct_stages": 6}, "min_distinct_stages"),
            ({"max_epoch_mismatch": -1}, "max_epoch_mismatch"),
            ({"unknown_stage": 7}, "unknown_stage"),
        )
        for processing, message in cases:
            with self.subTest(processing=processing):
                candidate = copy.deepcopy(base)
                candidate["processing"] = processing
                with self.assertRaisesRegex(ConfigurationError, message):
                    profile_from_mapping(candidate)


if __name__ == "__main__":
    unittest.main()
