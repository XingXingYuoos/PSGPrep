#!/usr/bin/env python3
"""Execute the README API and CLI workflows against deterministic synthetic data."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from examples.synthetic_quickstart import PROFILE, _write_example  # noqa: E402


def _run(arguments: list[str], environment: dict[str, str]) -> dict[str, object]:
    completed = subprocess.run(
        arguments,
        cwd=ROOT,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode:
        raise RuntimeError(
            f"Example command failed ({completed.returncode}): {' '.join(arguments)}\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return json.loads(completed.stdout) if completed.stdout.strip().startswith(("{", "[")) else {}


def main() -> int:
    """Run the documented quickstart, scan, preprocess, and validate commands."""

    environment = dict(os.environ)
    source_path = str(ROOT / "src")
    environment["PYTHONPATH"] = (
        source_path
        if not environment.get("PYTHONPATH")
        else source_path + os.pathsep + environment["PYTHONPATH"]
    )
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(prefix="sleepkit-readme-check-") as folder:
        root = Path(folder)
        _run(
            [
                sys.executable,
                str(ROOT / "examples" / "synthetic_quickstart.py"),
                "--output",
                str(root / "api-output"),
            ],
            environment,
        )
        demo = _run(
            [
                sys.executable,
                "-m",
                "sleep_kit",
                "demo",
                "--output",
                str(root / "installed-demo-output"),
            ],
            environment,
        )
        loader = _run(
            [
                sys.executable,
                str(ROOT / "examples" / "load_sequences.py"),
                str(root / "installed-demo-output"),
                "--batch-size",
                "1",
            ],
            environment,
        )
        input_root = root / "input"
        input_root.mkdir()
        _write_example(input_root)
        base = [sys.executable, "-m", "sleep_kit"]
        scan = _run(
            base
            + [
                "scan",
                "--profile",
                str(PROFILE),
                "--input-root",
                str(input_root),
                "--details",
            ],
            environment,
        )
        summary = _run(
            base
            + [
                "preprocess",
                "--profile",
                str(PROFILE),
                "--input-root",
                str(input_root),
                "--output-root",
                str(root / "cli-output"),
                "--channels",
                "EEG",
                "EOG",
            ],
            environment,
        )
        validation = _run(
            base + ["validate", "--output-root", str(root / "cli-output")],
            environment,
        )
    if scan.get("paired_records") != 1:
        raise RuntimeError("README scan example did not find exactly one record")
    if summary.get("processed_records") != 1:
        raise RuntimeError("README preprocess example did not process exactly one record")
    if validation.get("valid") is not True:
        raise RuntimeError("README validation example did not produce valid artifacts")
    if demo.get("valid") is not True or demo.get("total_epochs") != 20:
        raise RuntimeError("Installed offline demo did not produce 20 valid epochs")
    if loader.get("sequences") != 1 or loader.get("x_dtype") != "float32":
        raise RuntimeError("Downstream sequence loader did not read the demo artifact")
    print(
        json.dumps(
            {"valid": True, "workflows": ["python-api", "cli", "demo", "loader"]},
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
