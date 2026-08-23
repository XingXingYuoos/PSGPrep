# Python API

New code imports `sleep_kit`. Public path parameters accept both `str` and `pathlib.Path`.

## Discover records

```python
from pathlib import Path

from sleep_kit import scan

report = scan(
    "shhs1",
    input_root=Path("/path/to/shhs1/edfs"),
    annotation_root=Path("/path/to/shhs1/annotations"),
)

print(len(report.records))
print(report.unmatched_signals)
print(report.unmatched_annotations)
```

`scan(...) -> DiscoveryReport` loads a built-in profile name, YAML path, or existing `DatasetProfile`, then returns deterministic pairs and unmatched relative paths without reading signal samples.

## Preprocess a batch

```python
from sleep_kit import preprocess, validate_output

summary = preprocess(
    "shhs1",
    input_root="/path/to/shhs1/edfs",
    annotation_root="/path/to/shhs1/annotations",
    output_root="outputs/shhs1",
    channels=("C4", "E1"),
    target_sfreq=100,
    sequence_length=20,
    workers=4,
)

validation = validate_output("outputs/shhs1")
if not summary.succeeded or not validation.valid:
    raise RuntimeError(summary.as_dict(), validation.as_dict())
```

`preprocess(...) -> RunSummary` validates all setup before work begins. Expected record-level data errors are isolated, added to `errors.jsonl`, and counted in `failed_records`. Unsafe paths, invalid options, and ambiguous discovery raise a typed exception.

Keyword options:

| Parameter | Type | Default |
|---|---|---|
| `annotation_root` | `str | Path | None` | signal root |
| `channels` | `Sequence[str] | None` | all profile channels |
| `target_sfreq` | `float | None` | profile value |
| `normalization` | `none`, `recording_zscore`, `epoch_zscore`, or `None` | profile value |
| `sequence_length` | positive `int | None` | profile value |
| `output_format` | `npz`, `legacy`, or `both` | `npz` |
| `workers` | positive `int` | `1` |
| `limit` | positive `int | None` | all pairs |
| `overwrite` | `bool` | `False` |
| `fail_fast` | `bool` | `False` |
| `hash_ids` | `bool` | `False` |
| `hash_salt` | `bytes | None` | `None` |
| `require_complete_pairing` | `bool` | `False` |

`fail_fast=True` is valid only with one worker. `hash_ids=True` requires non-empty `hash_salt` bytes.

## Profiles and reports

- `list_profiles() -> tuple[str, ...]`
- `load_profile(name_or_path) -> DatasetProfile`
- `scan(...) -> DiscoveryReport`
- `preprocess(...) -> RunSummary`
- `validate_output(output_root) -> ValidationReport`

Reports have typed attributes and `as_dict()` methods. `RunSummary` and `ValidationReport` also implement read-only mapping access for the documented transition period.

Advanced callers may use `run_pipeline(profile, signal_root, output_root, options=RunOptions(...))`. Prefer `preprocess` unless constructing `RunOptions` directly reduces integration code.

## Exceptions

All package setup exceptions inherit from `SleepKitError`:

- `ConfigurationError`
- `PairingError`
- `SignalReadError`
- `AnnotationError`
- `ChannelResolutionError`
- `ProcessingError`
- `OutputValidationError`

Filesystem failures may also raise `OSError`. Record-level errors after a batch starts normally remain in the returned summary rather than escaping the call.
