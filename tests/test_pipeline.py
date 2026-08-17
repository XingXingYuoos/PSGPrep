from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from psgprep.config import load_profile
from psgprep.errors import ConfigurationError
from psgprep.models import RunOptions
from psgprep.outputs import validate_output
from psgprep.pipeline import run_pipeline


class PipelineTests(unittest.TestCase):
    def _source(self, root: Path, record_id: str = "S01R01") -> None:
        sfreq = 100.0
        n_epochs = 20
        time = np.arange(int(n_epochs * 30 * sfreq)) / sfreq
        data = np.stack(
            [
                25 * np.sin(2 * np.pi * 8 * time),
                10 * np.sin(2 * np.pi * 1 * time),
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

    def test_end_to_end_resume_and_validation(self) -> None:
        project = Path(__file__).parents[1]
        profile = load_profile(project / "examples" / "custom_dataset.yaml")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            output = root / "output"
            source.mkdir()
            self._source(source)
            summary = run_pipeline(
                profile,
                source,
                output,
                options=RunOptions(output_format="both"),
            )
            self.assertEqual(summary["processed_records"], 1)
            self.assertEqual(summary["failed_records"], 0)
            self.assertEqual(summary["total_sequences"], 1)
            validation = validate_output(output)
            self.assertTrue(validation["valid"], validation["errors"])
            self.assertEqual(validation["record_files"], 1)
            legacy_label = next((output / "legacy" / "label").glob("**/*.npy"))
            self.assertEqual(np.load(legacy_label, allow_pickle=False).dtype, np.int64)

            resumed = run_pipeline(
                profile, source, output, options=RunOptions(output_format="both")
            )
            self.assertEqual(resumed["skipped_records"], 1)
            self.assertEqual(resumed["total_epochs"], 20)
            manifest = [json.loads(line) for line in (output / "manifest.jsonl").read_text().splitlines()]
            self.assertEqual(manifest[0]["status"], "skipped_existing")
            with self.assertRaises(ConfigurationError):
                run_pipeline(
                    profile,
                    source,
                    output,
                    options=RunOptions(
                        output_format="both", normalization="recording_zscore"
                    ),
                )

    def test_hashed_run_omits_raw_id_and_source_path(self) -> None:
        project = Path(__file__).parents[1]
        profile = load_profile(project / "examples" / "custom_dataset.yaml")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            output = root / "output"
            source.mkdir()
            self._source(source, "PRIVATE01")
            summary = run_pipeline(
                profile,
                source,
                output,
                options=RunOptions(hash_ids=True, hash_salt=b"unit-test-secret"),
            )
            self.assertEqual(summary["failed_records"], 0)
            manifest_text = (output / "manifest.jsonl").read_text(encoding="utf-8")
            self.assertNotIn("PRIVATE01", manifest_text)
            row = json.loads(manifest_text)
            self.assertIsNone(row["source_signal"])
            self.assertEqual(len(row["record_id"]), 20)
            record_file = next((output / "records").glob("*.npz"))
            with np.load(record_file, allow_pickle=False) as archive:
                metadata = json.loads(str(archive["metadata_json"].item()))
            self.assertIsNone(metadata["channel_mapping"][0]["source"])
            self.assertNotIn("PRIVATE01", json.dumps(metadata))
            provenance = (output / "provenance.json").read_text(encoding="utf-8")
            self.assertNotIn("unit-test-secret", provenance)

    def test_output_cannot_be_nested_in_source(self) -> None:
        project = Path(__file__).parents[1]
        profile = load_profile(project / "examples" / "custom_dataset.yaml")
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            source.mkdir()
            with self.assertRaises(ConfigurationError):
                run_pipeline(profile, source, source / "outputs")


if __name__ == "__main__":
    unittest.main()
