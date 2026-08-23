# Migrating to SleepKit PSG 2.1

SleepKit PSG 2.1 combines the published `sleep-kit-psg` 1.x package with the audited PSGPrep 2.0 implementation. It is a major behavioral upgrade for 1.x users and a compatible transition release for PSGPrep 2.0 users.

## Package and command names

| Before | 2.1 replacement | Status |
|---|---|---|
| `pip install sleep-kit-psg` | `pip install sleep-kit-psg` | Unchanged |
| `import sleep_kit` | `import sleep_kit` | Unchanged namespace, redesigned API |
| `sleep_kit.fast_preprocess(...)` | `sleep_kit.preprocess(...)` | Old wrapper retained with `FutureWarning` |
| `sleepkit-process ...` | `sleepkit-psg preprocess ...` | Old command retained with warning |
| `import psgprep` | `import sleep_kit` | PSGPrep alias retained with `DeprecationWarning` |
| `psgprep ...` | `sleepkit-psg ...` | PSGPrep command retained with warning |

The compatibility names are transitional and may be removed in 3.0. New code should use only `sleep_kit` and `sleepkit-psg`.

## Python API

### SleepKit PSG 1.x

```python
import sleep_kit

sleep_kit.fast_preprocess(
    dataset_name="SHHS1",
    data_root="/path/to/shhs1",
    out_root="outputs",
    channels=["C4", "E1"],
    fs=100,
    seq_len=20,
)
```

### SleepKit PSG 2.1

```python
from sleep_kit import preprocess

summary = preprocess(
    "shhs1",
    input_root="/path/to/shhs1/edfs",
    annotation_root="/path/to/shhs1/annotations",
    output_root="outputs/shhs1",
    channels=("C4", "E1"),
    target_sfreq=100,
    sequence_length=20,
)

if not summary.succeeded:
    print(summary.as_dict())
```

`preprocess` returns a typed `RunSummary`; it never reports success only by printing. Expected record-level failures appear in `errors.jsonl` and increment `failed_records`. Invalid profiles, unsafe paths, and pairing setup raise a subclass of `SleepKitError`.

## CLI

The closest explicit replacement for the 1.x output and normalization behavior is:

```bash
sleepkit-psg preprocess \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --output-root outputs/shhs1 \
  --channels C4 E1 \
  --target-sfreq 100 \
  --normalization recording_zscore \
  --sequence-length 20 \
  --output-format legacy
```

Use `--output-format both` while migrating a downstream pipeline: validate the recommended record/sequence NPZ artifacts and compare the legacy NPY arrays before changing an established experiment.

## Behavioral changes from 1.x

| 1.x behavior | 2.1 behavior |
|---|---|
| Dataset rules in Python dictionaries | Validated, packaged YAML profiles with no runtime paths |
| Recursive extension scan plus fuzzy substring pairing | Deterministic named `record_id` regex pairing |
| Unknown dataset could fall back to SHHS1 | Unknown profile is an error |
| Missing channels or parser errors could be silently skipped | Per-record structured errors with type and message |
| Existing output could still be modified without ownership proof | Non-empty unowned output is rejected |
| Whole-record z-score was implicit | Normalization defaults to `none` and must be explicit |
| Channels followed internal order | Requested canonical channel order is preserved |
| Sampling rate and sequence length were loose arguments | Overrides are validated and included in the run-contract hash |
| NPY sequences only | Compressed record/sequence NPZ by default; legacy NPY remains optional |
| No provenance or completion proof | Provenance, manifest, QC, summary, errors, and atomic completion markers |
| Bare exceptions and printed progress | Typed setup errors, isolated record failures, standard logging, stable exit codes |

The outputs are intentionally not bit-for-bit identical. Version 2.1 uses polyphase resampling, explicit units, bounded alignment, deterministic IDs, safer filtering and atomic writes.

## Behavioral changes from PSGPrep 2.0

- The distribution name is now the existing PyPI project `sleep-kit-psg`.
- The canonical Python namespace is `sleep_kit`; `psgprep` is a compatibility wrapper.
- The canonical CLI is `sleepkit-psg`; `psgprep` is a compatibility command.
- `preprocess`, `scan`, and `list_profiles` provide a workflow-oriented public API.
- `RunSummary` and `ValidationReport` are typed mappings, so 2.0 code such as `summary["failed_records"]` still works.
- Channel order and target sampling-rate overrides are part of the output contract.
- `fail_fast=True` requires one worker so no background record can finish outside the reported manifest.
- Unrelated non-empty output directories and any input/output overlap are rejected.

## Output migration

Do not point 2.1 at a 1.x output directory. Choose a new empty directory, run a bounded subset, and compare:

1. File pairing and subject IDs from `scan --details`.
2. Canonical channel source/reference operations in `manifest.jsonl`.
3. Label counts, UNKNOWN handling, epoch count, and signal units in QC.
4. Representative waveforms, polarity, spectra, and hypnograms.
5. Subject-level train/validation/test grouping.

An output directory is tied to package version, canonical profile digest, channel order, target rate, normalization, sequence length, format, and ID-salt fingerprint. Changing any of these requires a new destination.
