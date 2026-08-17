# Output format

## Record NPZ

Each `records/<record_id>.npz` can be loaded with `numpy.load(path, allow_pickle=False)`.

| Field | Type and shape | Meaning |
|---|---|---|
| `x` | `float32 [N, C, T]` | N epochs, C channels, T samples per epoch |
| `y` | `int8 [N]` | Canonical stages `0..5` |
| `channels` | Unicode `[C]` | Profile-defined canonical channel names |
| `channel_kinds` | Unicode `[C]` | `eeg`, `eog`, `emg`, or `misc` |
| `sfreq` | scalar float64 | Output sampling rate in Hz |
| `epoch_seconds` | scalar float64 | Epoch duration |
| `metadata_json` | scalar Unicode | Version, IDs, mapping operation, and QC |

`x` is expressed in microvolts when `normalization=none`. With a z-score normalization option, values are dimensionless and that choice is recorded in metadata and provenance.

## Sequence NPZ

`sequences/<record_id>.npz` contains:

| Field | Type and shape |
|---|---|
| `x` | `float32 [S, L, C, T]` |
| `y` | `int8 [S, L]` |
| `channels` | Unicode `[C]` |
| `sfreq` | scalar float64 |
| `epoch_seconds` | scalar float64 |
| `sequence_length` | scalar int64 |

Only complete, non-overlapping sequences are emitted. By default, sequences containing label `5` are excluded. The record NPZ remains the authoritative epoch-level artifact.

## Manifest

`manifest.jsonl` contains one JSON object per attempted record. `status` is one of:

- `processed`
- `skipped_existing`
- `failed`

A processed row includes shape, channels, mapping, QC, relative source paths, relative output paths, and counts. A failed row includes `error_type` and `error`. When ID hashing is active, source paths and raw channel labels are omitted.

`completion/<record_id>.json` is written only after all selected outputs for that record have been atomically replaced. Its presence enables safe resume behavior.

## Provenance

`provenance.json` contains tool version, profile name, canonical profile SHA-256, a run-contract SHA-256, validation status, Python/platform versions, and run options. It excludes the identifier salt and absolute source paths. Hash-ID runs store only a salt fingerprint so a resume cannot silently use a different key.

## Legacy NPY layout

`--output-format legacy` or `both` creates:

```text
legacy/
├── seq/<subject_id>/<record_id>-0000-seq.npy
└── label/<subject_id>/<record_id>-0000-label.npy
```

Sequence arrays are `float32 [L, C, T]`; labels are `int64 [L]` for compatibility with the previous scripts. NPZ is preferred because it reduces small-file overhead and keeps metadata beside the arrays.
