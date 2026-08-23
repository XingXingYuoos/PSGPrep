from __future__ import annotations

import importlib
import io
import json
import logging
import shutil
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
        self.assertEqual(sleep_kit.__version__, "2.1.1")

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
            log_dir = root / "logs"
            log_file = log_dir / "run.log"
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
            log_file.unlink()
            log_dir.rmdir()

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(["validate", "--output-root", str(output)])
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(stdout.getvalue())["valid"])

    def test_preprocess_restores_logging_state(self) -> None:
        project = Path(__file__).parents[1]
        profile = project / "examples" / "custom_dataset.yaml"
        root_logger = logging.getLogger()
        package_logger = logging.getLogger("sleep_kit")
        root_state = (tuple(root_logger.handlers), root_logger.level, root_logger.disabled)
        package_state = (
            tuple(package_logger.handlers),
            package_logger.level,
            package_logger.propagate,
            package_logger.disabled,
        )
        sentinel = logging.NullHandler()
        package_logger.addHandler(sentinel)
        package_logger.setLevel(logging.ERROR)
        package_logger.propagate = True
        package_logger.disabled = False
        expected_package_state = (
            tuple(package_logger.handlers),
            package_logger.level,
            package_logger.propagate,
            package_logger.disabled,
        )
        try:
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                source = root / "source"
                source.mkdir()
                _write_record(source)
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    code = main(
                        [
                            "preprocess",
                            "--profile",
                            str(profile),
                            "--input-root",
                            str(source),
                            "--output-root",
                            str(root / "output"),
                            "--log-file",
                            str(root / "run.log"),
                        ]
                    )
            self.assertEqual(code, 0)
            self.assertEqual(
                (tuple(root_logger.handlers), root_logger.level, root_logger.disabled), root_state
            )
            self.assertEqual(
                (
                    tuple(package_logger.handlers),
                    package_logger.level,
                    package_logger.propagate,
                    package_logger.disabled,
                ),
                expected_package_state,
            )
        finally:
            package_logger.removeHandler(sentinel)
            package_logger.setLevel(package_state[1])
            package_logger.propagate = package_state[2]
            package_logger.disabled = package_state[3]

    def test_demo_is_offline_and_valid(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            output_root = Path(folder) / "demo-output"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(["demo", "--output", str(output_root)])
            result = json.loads(stdout.getvalue())
            self.assertEqual(code, 0)
            self.assertEqual(result["processed_records"], 1)
            self.assertEqual(result["total_epochs"], 20)
            self.assertEqual(result["total_sequences"], 1)
            self.assertTrue(result["valid"])
            self.assertTrue((output_root / "records" / "DEMO01.npz").is_file())

    @unittest.skipUnless(sys.platform == "win32", "Windows file-lock regression")
    def test_windows_log_directory_can_be_removed_immediately(self) -> None:
        project = Path(__file__).parents[1]
        profile = project / "examples" / "custom_dataset.yaml"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            output = root / "output"
            log_dir = root / "logs"
            log_file = log_dir / "run.log"
            source.mkdir()
            _write_record(source)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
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
            self.assertEqual(code, 0)
            log_file.unlink()
            log_dir.rmdir()
            shutil.rmtree(output)
            shutil.rmtree(source)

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
