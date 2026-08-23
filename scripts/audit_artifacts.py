#!/usr/bin/env python3
"""Audit release archives for identity, contents, privacy, and source parity."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
MAX_MEMBER_BYTES = 5 * 1024 * 1024
FORBIDDEN_PARTS = {
    ".git",
    ".github",
    ".idea",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    ".vscode",
    "__pycache__",
    "build",
    "dist",
}
FORBIDDEN_SUFFIXES = {
    ".bdf",
    ".edf",
    ".eannot",
    ".h5",
    ".hdf5",
    ".mat",
    ".npy",
    ".npz",
    ".pkl",
    ".pyc",
    ".rec",
}
TEXT_SUFFIXES = {"", ".cff", ".in", ".md", ".py", ".sh", ".toml", ".txt", ".yaml", ".yml"}
SENSITIVE_PATTERNS = {
    "personal absolute path": re.compile(rb"/(?:home|Users|data)/[A-Za-z0-9._-]+/"),
    "Windows user path": re.compile(rb"\b[A-Za-z]:\\(?:Users|Documents and Settings)\\"),
    "private key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "PyPI token": re.compile(rb"pypi-[A-Za-z0-9_-]{20,}"),
    "GitHub token": re.compile(rb"(?:gh[oprsu]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_name(
    name: str,
    size: int,
    errors: list[str],
    *,
    allowed_egg_info: str | None = None,
) -> None:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name:
        errors.append(f"unsafe archive path: {name}")
    if any(
        part in FORBIDDEN_PARTS or (part.endswith(".egg-info") and part != allowed_egg_info)
        for part in path.parts
    ):
        errors.append(f"forbidden archive member: {name}")
    if path.suffix.lower() in FORBIDDEN_SUFFIXES:
        errors.append(f"raw, generated, or cached data member: {name}")
    if size > MAX_MEMBER_BYTES:
        errors.append(f"archive member exceeds 5 MiB: {name} ({size} bytes)")


def _check_text(name: str, payload: bytes, errors: list[str]) -> None:
    if PurePosixPath(name).suffix.lower() not in TEXT_SUFFIXES:
        return
    for label, pattern in SENSITIVE_PATTERNS.items():
        if pattern.search(payload):
            errors.append(f"{label} in archive member: {name}")


def _wheel_members(path: Path, errors: list[str]) -> dict[str, bytes]:
    members: dict[str, bytes] = {}
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            _check_name(info.filename, info.file_size, errors)
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                errors.append(f"symbolic link in wheel: {info.filename}")
            if info.is_dir():
                continue
            payload = archive.read(info)
            _check_text(info.filename, payload, errors)
            members[info.filename] = payload
    return members


def _sdist_members(
    path: Path,
    errors: list[str],
    *,
    allowed_egg_info: str,
) -> dict[str, bytes]:
    members: dict[str, bytes] = {}
    with tarfile.open(path, mode="r:gz") as archive:
        for info in archive.getmembers():
            _check_name(
                info.name,
                info.size,
                errors,
                allowed_egg_info=allowed_egg_info,
            )
            if info.issym() or info.islnk():
                errors.append(f"link in source distribution: {info.name}")
            if not info.isfile():
                continue
            extracted = archive.extractfile(info)
            if extracted is None:
                errors.append(f"cannot read source distribution member: {info.name}")
                continue
            payload = extracted.read()
            _check_text(info.name, payload, errors)
            members[info.name] = payload
    return members


def _check_runtime_source(wheel: dict[str, bytes], errors: list[str]) -> None:
    for package in ("sleep_kit", "psgprep"):
        for source in sorted((ROOT / "src" / package).rglob("*")):
            if not source.is_file() or "__pycache__" in source.parts:
                continue
            archive_name = source.relative_to(ROOT / "src").as_posix()
            payload = wheel.get(archive_name)
            if payload is None:
                errors.append(f"wheel is missing runtime source: {archive_name}")
            elif payload != source.read_bytes():
                errors.append(f"wheel runtime source differs from checkout: {archive_name}")


def main(argv: list[str] | None = None) -> int:
    """Audit exactly one wheel and one source distribution."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory containing release archives")
    args = parser.parse_args(argv)
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    normalized_name = project["name"].replace("-", "_")
    version = project["version"]
    directory = args.directory.expanduser().resolve()
    expected_wheel = directory / f"{normalized_name}-{version}-py3-none-any.whl"
    expected_sdist = directory / f"{normalized_name}-{version}.tar.gz"
    actual = (
        sorted(path for path in directory.iterdir() if path.is_file()) if directory.is_dir() else []
    )
    expected = sorted([expected_sdist, expected_wheel])
    errors: list[str] = []
    if actual != expected:
        errors.append(
            "distribution directory must contain exactly the expected wheel and sdist: "
            f"expected={[path.name for path in expected]}, actual={[path.name for path in actual]}"
        )
    wheel: dict[str, bytes] = {}
    sdist: dict[str, bytes] = {}
    if expected_wheel.is_file():
        wheel = _wheel_members(expected_wheel, errors)
        _check_runtime_source(wheel, errors)
        profile_count = sum(
            name.startswith("sleep_kit/profiles/") and name.endswith(".yaml") for name in wheel
        )
        if profile_count != 22:
            errors.append(f"wheel contains {profile_count} profiles, expected 22")
        if "sleep_kit/demo.py" not in wheel:
            errors.append("wheel does not contain the offline demo module")
    if expected_sdist.is_file():
        sdist = _sdist_members(
            expected_sdist,
            errors,
            allowed_egg_info=f"{normalized_name}.egg-info",
        )
        for required_suffix in (
            "/examples/fetch_sleep_edf.py",
            "/examples/load_sequences.py",
            "/examples/synthetic_quickstart.py",
            "/benchmarks/preprocess_synthetic.py",
        ):
            if not any(name.endswith(required_suffix) for name in sdist):
                errors.append(f"source distribution is missing {required_suffix.lstrip('/')}")
    report = {
        "valid": not errors,
        "distribution": project["name"],
        "version": version,
        "wheel": None
        if not expected_wheel.is_file()
        else {
            "filename": expected_wheel.name,
            "files": len(wheel),
            "sha256": _sha256(expected_wheel),
        },
        "sdist": None
        if not expected_sdist.is_file()
        else {
            "filename": expected_sdist.name,
            "files": len(sdist),
            "sha256": _sha256(expected_sdist),
        },
        "errors": errors,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
