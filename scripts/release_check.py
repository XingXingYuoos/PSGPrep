#!/usr/bin/env python3
"""Fail closed on common packaging, privacy, syntax, profile, and test issues."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
REQUIRED = {
    ".github/workflows/ci.yml",
    ".github/workflows/release.yml",
    "README.md",
    "README.zh-CN.md",
    "MIGRATION.md",
    "VALIDATION_REPORT.md",
    "LICENSE",
    "NOTICE",
    "CITATION.cff",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "GITHUB_PUBLISH.md",
    "SECURITY.md",
    "pyproject.toml",
    "docs/cli.md",
    "docs/downstream_loading.md",
    "docs/faq.md",
    "docs/getting_started.md",
    "docs/performance_baseline.md",
    "docs/python_api.md",
    "docs/repository_settings.md",
    "docs/research_release_checklist.md",
    "docs/tutorial_sleep_edf.md",
    "scripts/audit_artifacts.py",
    "scripts/check_links.py",
}
FORBIDDEN_DIRS = {
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".idea",
    ".vscode",
    "build",
    "dist",
}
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
    "Windows user path": re.compile(r"\b[A-Za-z]:\\(?:Users|Documents and Settings)\\"),
    "dynamic eval": re.compile(r"\beval\s*\("),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "PyPI token": re.compile(r"pypi-[A-Za-z0-9_-]{20,}"),
    "GitHub token": re.compile(r"(?:gh[oprsu]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
}
TEXT_SUFFIXES = {"", ".cff", ".in", ".md", ".py", ".sh", ".toml", ".txt", ".yaml", ".yml"}


def fail(message: str, errors: list[str]) -> None:
    errors.append(message)


def is_git_ignored(path: Path) -> bool:
    try:
        completed = subprocess.run(
            ["git", "check-ignore", "--quiet", "--", path.as_posix()],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return False
    return completed.returncode == 0


def main() -> int:
    errors: list[str] = []
    missing = sorted(name for name in REQUIRED if not (ROOT / name).is_file())
    if missing:
        fail(f"missing required files: {missing}", errors)

    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if any(part == ".git" for part in relative.parts):
            continue
        if (
            path.is_dir()
            and (path.name in FORBIDDEN_DIRS or path.name.endswith(".egg-info"))
            and not (path.name.endswith(".egg-info") and is_git_ignored(relative))
        ):
            fail(f"forbidden generated/editor directory: {relative}", errors)
        if path.is_file() and path.suffix.lower() in DATA_SUFFIXES:
            fail(f"possible raw/generated data artifact: {relative}", errors)

    source_files = sorted(SRC.rglob("*.py"))
    text_files = sorted(
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and path.suffix.lower() in TEXT_SUFFIXES
        and ".git" not in path.relative_to(ROOT).parts
        and not any(part in FORBIDDEN_DIRS for part in path.relative_to(ROOT).parts)
        and not any(part.endswith(".egg-info") for part in path.relative_to(ROOT).parts)
    )
    for path in text_files:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeError as exc:
            fail(f"non-UTF-8 text file {path.relative_to(ROOT)}: {exc}", errors)
            continue
        if path.suffix == ".py":
            try:
                compile(text, str(path), "exec")
            except SyntaxError as exc:
                fail(f"syntax error in {path.relative_to(ROOT)}: {exc}", errors)
        for label, pattern in SOURCE_PATTERNS.items():
            if pattern.search(text):
                fail(f"{label} in {path.relative_to(ROOT)}", errors)

    sys.path.insert(0, str(SRC))
    try:
        from sleep_kit import __version__
        from sleep_kit.config import list_builtin_profiles, load_profile

        profiles = list_builtin_profiles()
        for name in profiles:
            load_profile(name)
        statuses = {name: load_profile(name).validation_status for name in profiles}
        bounded = sorted(
            name for name, status in statuses.items() if status == "bounded-smoke-tested"
        )
        unverified = sorted(
            name for name, status in statuses.items() if status == "migrated-unverified"
        )
        if len(bounded) != 18 or unverified != ["dcsm", "dod", "mass13", "wsc"]:
            fail(
                "profile evidence boundary changed without updating the release audit: "
                f"bounded={len(bounded)}, migrated-unverified={unverified}",
                errors,
            )
        load_profile(ROOT / "examples" / "custom_dataset.yaml")
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version_match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
        package_version = version_match.group(1) if version_match else None
        if package_version != __version__:
            fail(
                f"version mismatch: pyproject={package_version}, package={__version__}",
                errors,
            )
        if 'name = "sleep-kit-psg"' not in pyproject:
            fail("distribution name is not sleep-kit-psg", errors)
        if 'sleepkit-psg = "sleep_kit.cli:main"' not in pyproject:
            fail("canonical sleepkit-psg entry point is missing", errors)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        readme_zh = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
        for name, text in (("README.md", readme), ("README.zh-CN.md", readme_zh)):
            if "<img" in text or 'align="center"' in text:
                fail(f"{name} contains centered or embedded hero imagery", errors)
            if "sleepkit-psg demo --output sleepkit-demo" not in text:
                fail(f"{name} does not contain the installed demo command", errors)
            if "migrated-unverified" not in text or "18" not in text:
                fail(f"{name} does not state the bounded profile evidence", errors)
        cli_source = (SRC / "sleep_kit" / "cli.py").read_text(encoding="utf-8")
        if "logging.basicConfig" in cli_source:
            fail("CLI must not reconfigure the host root logger", errors)
        release_workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(
            encoding="utf-8"
        )
        for required in (
            "environment:\n      name: pypi",
            "id-token: write",
            "pypa/gh-action-pypi-publish@",
            "release-distributions",
        ):
            if required not in release_workflow:
                fail(f"release workflow is missing {required!r}", errors)
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        if f"version: {__version__}" not in citation:
            fail("CITATION.cff version does not match the package", errors)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        if f"[{__version__}]" not in changelog:
            fail("CHANGELOG.md has no section for the package version", errors)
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
        completed = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_examples.py")],
            cwd=ROOT,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )
        if completed.returncode:
            fail(
                "README examples failed:\n" + completed.stdout + completed.stderr,
                errors,
            )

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
