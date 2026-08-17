#!/usr/bin/env python3
"""Fail closed on common packaging, privacy, syntax, profile, and test issues."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
REQUIRED = {
    "README.md",
    "README_zh.md",
    "VALIDATION_REPORT.md",
    "LICENSE",
    "NOTICE",
    "CITATION.cff",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "GITHUB_PUBLISH.md",
    "SECURITY.md",
    "pyproject.toml",
}
FORBIDDEN_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".idea", ".vscode", "build", "dist"}
DATA_SUFFIXES = {
    ".edf",
    ".bdf",
    ".rec",
    ".h5",
    ".hdf5",
    ".mat",
    ".npy",
    ".npz",
    ".xml",
    ".csv",
    ".tsv",
    ".eannot",
    ".hea",
    ".pkl",
}
SOURCE_PATTERNS = {
    "private IPv4 path": re.compile(
        r"(?:10(?:\.[0-9]{1,3}){3}|"
        r"172\.(?:1[6-9]|2[0-9]|3[01])(?:\.[0-9]{1,3}){2}|"
        r"192\.168(?:\.[0-9]{1,3}){2})"
    ),
    "personal absolute path": re.compile(r"/(?:home|Users|data)/[A-Za-z0-9._-]+/"),
    "Windows drive path": re.compile(r"[A-Za-z]:\\"),
    "dynamic eval": re.compile(r"\beval\s*\("),
}


def fail(message: str, errors: list[str]) -> None:
    errors.append(message)


def main() -> int:
    errors: list[str] = []
    missing = sorted(name for name in REQUIRED if not (ROOT / name).is_file())
    if missing:
        fail(f"missing required files: {missing}", errors)

    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if any(part == ".git" for part in relative.parts):
            continue
        if path.is_dir() and (
            path.name in FORBIDDEN_DIRS or path.name.endswith(".egg-info")
        ):
            fail(f"forbidden generated/editor directory: {relative}", errors)
        if path.is_file() and path.suffix.lower() in DATA_SUFFIXES:
            fail(f"possible raw/generated data artifact: {relative}", errors)

    source_files = sorted(SRC.rglob("*.py"))
    for path in source_files:
        text = path.read_text(encoding="utf-8")
        try:
            compile(text, str(path), "exec")
        except SyntaxError as exc:
            fail(f"syntax error in {path.relative_to(ROOT)}: {exc}", errors)
        for label, pattern in SOURCE_PATTERNS.items():
            if pattern.search(text):
                fail(f"{label} in {path.relative_to(ROOT)}", errors)

    sys.path.insert(0, str(SRC))
    try:
        from psgprep import __version__
        from psgprep.config import list_builtin_profiles, load_profile

        profiles = list_builtin_profiles()
        for name in profiles:
            load_profile(name)
        load_profile(ROOT / "examples" / "custom_dataset.yaml")
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version_match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
        package_version = version_match.group(1) if version_match else None
        if package_version != __version__:
            fail(
                f"version mismatch: pyproject={package_version}, package={__version__}",
                errors,
            )
    except Exception as exc:
        fail(f"profile validation failed: {exc}", errors)
        profiles = []

    if not errors:
        environment = dict(os.environ)
        environment["PYTHONPATH"] = str(SRC)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        completed = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=ROOT,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )
        if completed.returncode:
            fail("unit tests failed:\n" + completed.stdout + completed.stderr, errors)

    report = {
        "valid": not errors,
        "python_files": len(source_files),
        "builtin_profiles": len(profiles),
        "errors": errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
