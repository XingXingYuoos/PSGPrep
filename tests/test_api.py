from __future__ import annotations

import tempfile
import unittest
import warnings
from pathlib import Path

import numpy as np

import sleep_kit
from sleep_kit.errors import ConfigurationError, PairingError


def _write_record(root: Path, record_id: str = "S01R01") -> None:
    sfreq = 100.0
    n_epochs = 20
    time = np.arange(int(n_epochs * 30 * sfreq)) / sfreq
    data = np.stack(
        [
            25 * np.sin(2 * np.pi * 8 * time),
            10 * np.sin(2 * np.pi * time),
        ]
    ).astype(np.float32)
    np.savez_compressed(
        root / f"{record_id}.npz",
        data=data,
        channels=np.asarray(["EEG-C4-M1", "EOG-E1-M2"]),
        sfreq=np.asarray(sfreq),
        unit=np.asarray("uV"),
    )
    labels = [0, 1, 2, 3, 4] * 4
    (root / f"{record_id}.stages.txt").write_text(
        "\n".join(str(value) for value in labels) + "\n", encoding="utf-8"
    )


class PublicApiTests(unittest.TestCase):
    @property
    def profile_path(self) -> Path:
        return Path(__file__).parents[1] / "examples" / "custom_dataset.yaml"

    def test_workflow_accepts_str_and_path_and_preserves_channel_order(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            output = root / "output"
            source.mkdir()
            _write_record(source)

            discovery = sleep_kit.scan(str(self.profile_path), source)
            self.assertEqual(len(discovery.records), 1)
            summary = sleep_kit.preprocess(
                self.profile_path,
                str(source),
                output,
                channels=["EOG", "EEG"],
                target_sfreq=50.0,
            )
            self.assertTrue(summary.succeeded)
            self.assertEqual(summary.processed_records, 1)
            with np.load(next((output / "records").glob("*.npz")), allow_pickle=False) as data:
                self.assertEqual(data["channels"].tolist(), ["EOG", "EEG"])
                self.assertEqual(data["x"].shape, (20, 2, 1500))

    def test_nonempty_unowned_output_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            output = root / "output"
            source.mkdir()
            output.mkdir()
            (output / "unrelated.txt").write_text("keep", encoding="utf-8")
            _write_record(source)
            with self.assertRaisesRegex(ConfigurationError, "non-empty"):
                sleep_kit.preprocess(self.profile_path, source, output)
            self.assertEqual((output / "unrelated.txt").read_text(encoding="utf-8"), "keep")

    def test_output_cannot_contain_input(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            source.mkdir()
            _write_record(source)
            with self.assertRaisesRegex(ConfigurationError, "overlap"):
                sleep_kit.preprocess(self.profile_path, source, root)

    def test_option_validation_is_actionable(self) -> None:
        profile = sleep_kit.load_profile(self.profile_path)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            source.mkdir()
            _write_record(source)
            cases = (
                ({"workers": 0}, "workers"),
                ({"workers": 2, "fail_fast": True}, "fail_fast"),
                ({"sequence_length": 0}, "sequence_length"),
                ({"target_sfreq": 0}, "target_sfreq"),
                ({"channels": ["EEG", "EEG"]}, "duplicates"),
            )
            for options, message in cases:
                with (
                    self.subTest(options=options),
                    self.assertRaisesRegex(ConfigurationError, message),
                ):
                    sleep_kit.preprocess(profile, source, root / message, **options)

    def test_fast_preprocess_warns_and_uses_profile_lookup(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "missing"
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                with self.assertRaises(PairingError):
                    sleep_kit.fast_preprocess("SHHS1", missing, Path(folder) / "output")
            self.assertTrue(any("deprecated" in str(item.message) for item in caught))


if __name__ == "__main__":
    unittest.main()
