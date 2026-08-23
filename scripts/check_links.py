#!/usr/bin/env python3
"""Check local Markdown targets and, optionally, external HTTP links."""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+['\"][^)]*['\"])?\)")
AUTOLINK = re.compile(r"<(https?://[^>]+)>")
SKIP_SCHEMES = {"mailto", "tel"}


def _markdown_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.md")
        if ".git" not in path.parts
        and not any(part in {"build", "dist", ".mypy_cache"} for part in path.parts)
    )


def _links(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    return {match.group(1) for match in MARKDOWN_LINK.finditer(text)} | set(AUTOLINK.findall(text))


def _check_external(url: str) -> str | None:
    clean_url, _fragment = urllib.parse.urldefrag(url)
    request = urllib.request.Request(
        clean_url,
        headers={"User-Agent": "sleep-kit-psg-link-check"},
        method="HEAD",
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                if 200 <= response.status < 400:
                    return None
                return f"HTTP {response.status}"
        except urllib.error.HTTPError as exc:
            if exc.code == 405:
                request = urllib.request.Request(
                    clean_url,
                    headers={"User-Agent": "sleep-kit-psg-link-check"},
                    method="GET",
                )
                continue
            if exc.code in {429, 500, 502, 503, 504} and attempt < 2:
                time.sleep(1 + attempt)
                continue
            return f"HTTP {exc.code}"
        except (OSError, TimeoutError) as exc:
            if attempt < 2:
                time.sleep(1 + attempt)
                continue
            return str(exc)
    return "request failed"


def main(argv: list[str] | None = None) -> int:
    """Validate every Markdown link target."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--external", action="store_true", help="also request HTTP(S) targets")
    args = parser.parse_args(argv)
    errors: list[str] = []
    external_sources: dict[str, list[str]] = {}
    files = _markdown_files()
    checked_local = 0
    for source in files:
        for raw_target in sorted(_links(source)):
            target = raw_target.strip("<>")
            parsed = urllib.parse.urlparse(target)
            if parsed.scheme in {"http", "https"}:
                external_sources.setdefault(target, []).append(source.relative_to(ROOT).as_posix())
                continue
            if parsed.scheme in SKIP_SCHEMES or target.startswith("#"):
                continue
            if parsed.scheme:
                errors.append(f"{source.relative_to(ROOT)}: unsupported link scheme in {target}")
                continue
            relative_target = urllib.parse.unquote(parsed.path)
            destination = (source.parent / relative_target).resolve()
            try:
                destination.relative_to(ROOT)
            except ValueError:
                errors.append(f"{source.relative_to(ROOT)}: link escapes repository: {target}")
                continue
            checked_local += 1
            if not destination.exists():
                errors.append(f"{source.relative_to(ROOT)}: missing target: {target}")
    checked_external = 0
    if args.external:
        for target, sources in sorted(external_sources.items()):
            checked_external += 1
            failure = _check_external(target)
            if failure is not None:
                errors.append(f"{', '.join(sources)}: {target}: {failure}")
    print(
        json.dumps(
            {
                "valid": not errors,
                "markdown_files": len(files),
                "local_links": checked_local,
                "external_links": checked_external,
                "errors": errors,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
