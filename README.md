<p align="center">
  <img src="assets/psgprep-social-preview.svg" width="100%" alt="PSGPrep — auditable PSG preprocessing for reproducible sleep-staging research">
</p>

<h1 align="center">PSGPrep</h1>

<p align="center"><strong>One pipeline for reproducible PSG sleep-staging data preparation.</strong></p>

<p align="center">
  <a href="https://github.com/lijinyang439-arch/PSGPrep/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/lijinyang439-arch/PSGPrep/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&amp;logoColor=white">
  <img alt="22 dataset profiles" src="https://img.shields.io/badge/dataset_profiles-22-16A085">
  <a href="LICENSE"><img alt="Apache-2.0 license" src="https://img.shields.io/badge/license-Apache--2.0-blue.svg"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/dataset_profiles.md">Dataset profiles</a> ·
  <a href="docs/output_format.md">Output contract</a> ·
  <a href="VALIDATION_REPORT.md">Validation evidence</a> ·
  <a href="README_zh.md">简体中文</a>
</p>

PSGPrep turns heterogeneous polysomnography recordings and sleep-stage annotations into consistent arrays with an explicit, reviewable processing contract. Dataset assumptions live in versioned YAML profiles; pairing, channel mapping, alignment, QC, and provenance run through one reusable CLI and Python API.

It is a ground-up engineering rewrite of [PSG_data_prepare](https://github.com/XingXingYuoos/PSG_data_prepare). If PSGPrep saves you from maintaining another dataset-specific preprocessing script, consider giving the project a ⭐ so other sleep researchers can find it.

## Why PSGPrep?

| Common failure mode | PSGPrep's contract |
|---|---|
| Paths, channels, and label rules are buried in one-off scripts | **22 versioned YAML profiles** make dataset assumptions inspectable |
| Signal and annotation files are paired by list order | **Deterministic IDs and regex pairing** expose every unmatched file |
| Preprocessing choices disappear after arrays are saved | **Manifest, QC, provenance, and a contract hash** travel with each run |
| Errors are skipped and datasets appear cleaner than they are | **Per-record errors and strict validation** keep failures visible |
| Private source locations leak into shared outputs | **Relative paths and optional HMAC IDs** reduce disclosure risk |

The pipeline covers filtering, resampling, 30-second epoching, label harmonization, alignment, normalization, sequence generation, atomic writes, and resumable execution. Eighteen profiles have bounded real-record smoke-test evidence; validation scope and limitations are recorded in [VALIDATION_REPORT.md](VALIDATION_REPORT.md).

> [!IMPORTANT]
> This repository contains software and dataset profiles only—no PSG recordings, annotations, credentials, or participant data. Dataset access agreements and citation requirements remain the user's responsibility.

## Installation

Python 3.10 or newer is required.

```bash
git clone https://github.com/lijinyang439-arch/PSGPrep.git
cd PSGPrep
python -m pip install -e .
```

Install HDF5 support for DOD or PhysioNet 2018:

```bash
python -m pip install -e '.[hdf5]'
```

## Quick start

List the packaged profiles and their validation status:

```bash
psgprep profiles
psgprep show-profile shhs1
```

Scan file pairing without loading any signal:

```bash
psgprep scan \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --details
```

Add `--require-complete-pairing` when any unmatched file should fail the scan or preprocessing run. It is optional because several public snapshots legitimately contain annotation-only or signal-only files that must remain visible in the summary.

Run preprocessing:

```bash
psgprep preprocess \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --output-root outputs/shhs1 \
  --workers 4
```

Validate generated record files:

```bash
psgprep validate --output-root outputs/shhs1
```

The same pipeline is available as a Python API:

```python
from psgprep import RunOptions, load_profile, run_pipeline

summary = run_pipeline(
    load_profile("shhs1"),
    signal_root="/path/to/shhs1/edfs",
    annotation_root="/path/to/shhs1/annotations",
    output_root="outputs/shhs1",
    options=RunOptions(workers=4),
)
```

Use `--output-format both --normalization recording_zscore` when a downstream model needs the original project's 20-epoch NPY layout and whole-recording z-score behavior. These choices are explicit rather than hidden defaults.

## Scientific defaults

- Epoch duration: 30 seconds.
- Target sampling rate: 100 Hz.
- Canonical labels: `W=0`, `N1=1`, `N2=2`, `N3/N4=3`, `REM=4`, `UNKNOWN=5`.
- EEG/EOG passband: 0.3–35 Hz unless a profile says otherwise.
- Normalization: `none`. Model-specific normalization should not be silently baked into a shared dataset.
- Leading and trailing UNKNOWN epochs: trimmed; internal UNKNOWN epochs remain in record NPZ files.
- Sleep-EDF profiles additionally retain at most 30 minutes of Wake before the first and after the last sleep epoch.
- Sequences: 20 epochs by default; sequences containing UNKNOWN are excluded by default.
- Signal/label mismatch: strict and bounded unless a profile explicitly chooses truncation.

Every setting is stored in `provenance.json`. Channel mappings and QC are stored per record in `manifest.jsonl` and in the record's `metadata_json`.

An output directory is bound to a processing-contract hash. Reusing it with a different profile, normalization, channel selection, sequence layout, software version, or ID key is rejected; use a new output directory instead.

## Output contract

```text
output-root/
├── records/<record_id>.npz
├── sequences/<record_id>.npz
├── completion/<record_id>.json
├── manifest.jsonl
├── errors.jsonl
├── provenance.json
└── summary.json
```

Record NPZ arrays:

- `x`: `float32 [epoch, channel, sample]`
- `y`: `int8 [epoch]`
- `channels`: canonical output channel names
- `channel_kinds`: EEG/EOG/EMG/misc
- `sfreq`, `epoch_seconds`
- `metadata_json`: source/reference mapping and QC

Sequence NPZ arrays use `float32 [sequence, epoch, channel, sample]` and `int8 [sequence, epoch]`. See [the output specification](docs/output_format.md).

## Dataset profiles

Twenty-two profiles migrate the datasets and formats found in the previous public repository and local preprocessing folder. A profile marked `migrated-unverified` is an explicit starting contract, **not a claim that every recording in every release has passed validation**. Run `scan`, inspect representative EDF headers, and complete the checklist in [dataset profiles](docs/dataset_profiles.md) before a production run.

Eighteen currently accessible profiles also carry `bounded-smoke-tested`: all filenames were paired on the local snapshot and one deterministic real record passed the end-to-end pipeline plus artifact validation. Exact recording-pair counts, exclusions, software versions, and limits are in [VALIDATION_REPORT.md](VALIDATION_REPORT.md).

You can copy [the custom profile example](examples/custom_dataset.yaml) and point `--profile` to the new YAML file. Profiles contain no local data path; roots are always supplied at runtime.

## Privacy

Source paths written to manifests are relative, never absolute. For private datasets, pseudonymize IDs:

```bash
psgprep preprocess \
  --profile /path/to/private_profile.yaml \
  --input-root /path/to/data \
  --output-root outputs/private \
  --hash-ids \
  --id-salt-file /secure/location/id_salt.txt
```

The salt is never copied to the output. A SHA-256 fingerprint is stored only to prevent accidentally resuming with a different key. Use a high-entropy salt (for example, 32 random bytes). Pseudonymization is not anonymization; inspect artifacts before sharing them.

## Reproducibility and model splits

`subject_id` is distinct from `record_id`. Split training, validation, and test data by subject, not by epoch or sequence. Visits from the same participant must remain in one split. PSGPrep records the grouping key but intentionally does not decide a study's experimental split.

## Development

```bash
python scripts/release_check.py
python -m build
```

The release audit runs the standard-library test suite, validates every YAML profile, checks Python syntax, and rejects common local-path/data-artifact leaks. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Citation and license

Use the metadata in [CITATION.cff](CITATION.cff), cite every source dataset separately, and report the exact profile plus its SHA-256 digest from `provenance.json`.

PSGPrep is licensed under Apache-2.0. That license covers this software only, not any processed dataset.
