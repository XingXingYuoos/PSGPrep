"""Canonical five-class stage mapping with an explicit UNKNOWN class."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping, Sequence

from .errors import AnnotationError

STAGE_NAMES = {0: "W", 1: "N1", 2: "N2", 3: "N3", 4: "REM", 5: "UNKNOWN"}

_TEXT_STAGE_MAP = {
    "w": 0,
    "wake": 0,
    "sleep stage w": 0,
    "sleep stage wake": 0,
    "n1": 1,
    "nrem1": 1,
    "stage1": 1,
    "stage 1": 1,
    "sleep stage n1": 1,
    "sleep stage 1": 1,
    "n2": 2,
    "nrem2": 2,
    "stage2": 2,
    "stage 2": 2,
    "sleep stage n2": 2,
    "sleep stage 2": 2,
    "n3": 3,
    "n4": 3,
    "nrem3": 3,
    "nrem4": 3,
    "stage3": 3,
    "stage4": 3,
    "stage 3": 3,
    "stage 4": 3,
    "sleep stage n3": 3,
    "sleep stage 3": 3,
    "sleep stage 4": 3,
    "r": 4,
    "rem": 4,
    "sleep stage r": 4,
    "sleep stage rem": 4,
    "?": 5,
    "unknown": 5,
    "unknownstage": 5,
    "unscored": 5,
    "movement time": 5,
    "nan": 5,
}


def normalize_stage_label(value: object) -> str:
    text = str(value).replace("\ufeff", "").strip().lower()
    return re.sub(r"\s+", " ", text)


class StageMapper:
    """Map raw labels without guessing dataset-specific numeric semantics."""

    def __init__(self, stage_map: Mapping[str, int] | None = None):
        self.mapping = dict(_TEXT_STAGE_MAP)
        if stage_map:
            for raw, canonical in stage_map.items():
                value = int(canonical)
                if value not in STAGE_NAMES:
                    raise AnnotationError(f"Invalid canonical stage {value!r} for {raw!r}")
                self.mapping[normalize_stage_label(raw)] = value

    def maybe_map(self, raw: object) -> int | None:
        return self.mapping.get(normalize_stage_label(raw))

    def map(self, raw: object) -> int:
        mapped = self.maybe_map(raw)
        if mapped is None:
            raise AnnotationError(f"Unmapped sleep-stage label: {raw!r}")
        return mapped

    def map_many(self, labels: Sequence[object]) -> tuple[list[int], dict[str, int]]:
        counts = Counter(normalize_stage_label(item) for item in labels)
        return [self.map(item) for item in labels], dict(sorted(counts.items()))
