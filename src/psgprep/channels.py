"""Deterministic and auditable channel resolution."""

from __future__ import annotations

import re
from collections.abc import Sequence

from .errors import ChannelResolutionError
from .models import ChannelMatch, ChannelSpec


def normalize_channel_name(name: str) -> str:
    return "".join(char for char in name.upper() if char.isalnum())


def _matches(alias: str, raw_name: str, method: str) -> bool:
    if method == "exact":
        return alias.casefold() == raw_name.casefold()
    if method == "normalized":
        return normalize_channel_name(alias) == normalize_channel_name(raw_name)
    if method == "regex":
        return re.fullmatch(alias, raw_name, flags=re.IGNORECASE) is not None
    raise ChannelResolutionError(f"Unsupported channel match method: {method}")


def _resolve_one(
    aliases: Sequence[str], raw_names: Sequence[str], method: str, role: str
) -> str | None:
    for alias in aliases:
        matches = [raw for raw in raw_names if _matches(alias, raw, method)]
        if len(matches) > 1:
            raise ChannelResolutionError(
                f"Alias {alias!r} for {role} matched multiple channels: {matches}"
            )
        if matches:
            return matches[0]
    return None


def resolve_channels(
    raw_names: Sequence[str], specs: Sequence[ChannelSpec]
) -> tuple[ChannelMatch, ...]:
    matches: list[ChannelMatch] = []
    used_sources: dict[str, str] = {}
    for spec in specs:
        source = _resolve_one(spec.sources, raw_names, spec.match, f"{spec.name} source")
        if source is None:
            if spec.required:
                raise ChannelResolutionError(
                    f"Required channel {spec.name!r} was not found. "
                    f"Candidates={list(spec.sources)!r}; available={list(raw_names)!r}"
                )
            continue

        previous = used_sources.get(source)
        if previous is not None:
            raise ChannelResolutionError(
                f"Raw channel {source!r} was selected for both {previous!r} and {spec.name!r}"
            )
        used_sources[source] = spec.name

        pre_referenced = any(
            _matches(alias, source, spec.match) for alias in spec.pre_referenced
        )
        reference = None
        if spec.references and not pre_referenced:
            reference = _resolve_one(
                spec.references, raw_names, spec.match, f"{spec.name} reference"
            )
            if reference is None and spec.reference_required:
                raise ChannelResolutionError(
                    f"Channel {spec.name!r} requires a reference. "
                    f"Candidates={list(spec.references)!r}"
                )
            if reference == source:
                raise ChannelResolutionError(
                    f"Channel {spec.name!r} resolved to the same source and reference: {source!r}"
                )

        matches.append(
            ChannelMatch(
                name=spec.name,
                kind=spec.kind,
                source=source,
                reference=reference,
                pre_referenced=pre_referenced,
            )
        )
    if not matches:
        raise ChannelResolutionError("No output channel could be resolved")
    return tuple(matches)
