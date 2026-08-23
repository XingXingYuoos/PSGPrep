from __future__ import annotations

import importlib
import io
import json
import sys
import tempfile
import unittest
import warnings
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np

import sleep_kit
from sleep_kit.cli import main


def _write_record(root: Path) -> None:
    sfreq = 100.0
    n_epochs = 20
    time = np.arange(int(n_epochs * 30 * sfreq)) / sfreq
    data = np.stack([20 * np.sin(2 * np.pi * 8 * time), 8 * np.sin(2 * np.pi * time)]).astype(
        np.float32
    )
    np.savez_compressed(
        root / "S01R01.npz",
        data=data,
        channels=np.asarray(["EEG-C4-M1", "EOG-E1-M2"]),
        sfreq=np.asarray(sfreq),
        unit=np.asarray("uV"),
    )
    (root / "S01R01.stages.txt").write_text(
        "\n".join(str(value) for value in [0, 1, 2, 3, 4] * 4) + "\n",
        encoding="utf-8",
    )


class CliTests(unittest.TestCase):
    def test_public_python_api(self) -> None:
        self.assertTrue(callable(sleep_kit.load_profile))
        self.assertTrue(callable(sleep_kit.run_pipeline))
        self.assertTrue(callable(sleep_kit.preprocess))
        self.assertTrue(callable(sleep_kit.scan))
        self.assertEqual(sleep_kit.__version__, "2.1.0")

    def test_profiles_json(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            code = main(["profiles", "--json"])
        self.assertEqual(code, 0)
        rows = json.loads(output.getvalue())
        self.assertGreaterEqual(len(rows), 20)
        self.assertIn("validation_status", rows[0])

    def test_preprocess_and_validate_exit_codes(self) -> None:
        project = Path(__file__).parents[1]
        profile = project / "examples" / "custom_dataset.yaml"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            output = root / "output"
            log_file = root / "run.log"
            source.mkdir()
            _write_record(source)
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = main(
                    [
                        "preprocess",
                        "--profile",
                        str(profile),
                        "--input-root",
                        str(source),
                        "--output-root",
                        str(output),
                        "--log-file",
                        str(log_file),
                    ]
                )
            self.assertEqual(code, 0, stderr.getvalue())
            self.assertEqual(json.loads(stdout.getvalue())["processed_records"], 1)
            self.assertIn("Finished profile", log_file.read_text(encoding="utf-8"))

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(["validate", "--output-root", str(output)])
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(stdout.getvalue())["valid"])

    def test_configuration_error_returns_two(self) -> None:
        stderr = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(stderr):
            code = main(
                [
                    "scan",
                    "--profile",
                    "shhs1",
                    "--input-root",
                    str(Path(folder) / "missing"),
                ]
            )
        self.assertEqual(code, 2)
        self.assertIn("Signal root is not a directory", stderr.getvalue())

    def test_psgprep_namespace_remains_deprecated_compatible(self) -> None:
        sys.modules.pop("psgprep", None)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            module = importlib.import_module("psgprep")
        self.assertEqual(module.__version__, sleep_kit.__version__)
        self.assertTrue(callable(module.run_pipeline))
        self.assertTrue(any("deprecated" in str(item.message) for item in caught))


if __name__ == "__main__":
    unittest.main()
