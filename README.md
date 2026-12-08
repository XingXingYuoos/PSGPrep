![SleepKit PSG — Auditable PSG Preprocessing Pipeline](assets/hero-banner.svg)

[![CI](https://img.shields.io/github/actions/workflow/status/XingXingYuoos/PSGPrep/ci.yml?style=flat&label=CI&labelColor=1D1D1F&color=0071E3)](https://github.com/XingXingYuoos/PSGPrep/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/badge/PyPI-sleep--kit--psg-0071E3?style=flat&labelColor=1D1D1F)](https://pypi.org/project/sleep-kit-psg/)
[![Python](https://img.shields.io/badge/Python-3.10%20--%203.14-3A3A3C?style=flat&labelColor=1D1D1F)](pyproject.toml)
[![Profiles](https://img.shields.io/badge/Profiles-22%20Cohorts-3A3A3C?style=flat&labelColor=1D1D1F)](docs/dataset_profiles.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-3A3A3C?style=flat&labelColor=1D1D1F)](LICENSE)

**English** / [简体中文](README.zh-CN.md)

SleepKit PSG turns PSG recordings and scored hypnograms into checked NumPy arrays for reproducible sleep-staging research.

```bash
python -m pip install sleep-kit-psg
sleepkit-psg demo --output sleepkit-demo
```

The demo is generated locally, uses no network, and finishes with this JSON:

```json
{
  "output": "sleepkit-demo",
  "processed_records": 1,
  "total_epochs": 20,
  "total_sequences": 1,
  "valid": true
}
```

> **Evidence boundary**: The demo validates software installation and output structure, not clinical correctness. Real-data evidence is limited to one-record smoke tests for 18 profiles; `dcsm`, `dod`, `mass13`, and `wsc` remain `migrated-unverified`. SleepKit PSG is not a medical device.

---

## Prepare a dataset

Inspect pairing before reading signal samples:

```bash
sleepkit-psg scan \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --details
```

Then preprocess selected channels and validate every written artifact:

```bash
sleepkit-psg preprocess \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --output-root outputs/shhs1 \
  --channels C4 E1 \
  --target-sfreq 100 \
  --workers 4

sleepkit-psg validate --output-root outputs/shhs1
```

Input paths accept `str` and `pathlib.Path` in Python. The CLI reports progress on standard error, returns JSON on standard output, and uses exit codes `0` for success, `1` for completed work with failures, and `2` for invalid invocation or setup.

## What the package does

- Pairs recordings and annotations with profile-defined regular expressions and keeps unmatched files visible.
- Resolves EEG, EOG, EMG, and reference channels in the requested order.
- Reads EDF/BDF/REC through MNE, plus documented NPZ, MATLAB, HDF5, XML, text, table, and EDF-annotation contracts.
- Applies explicit filters, resampling, epoch alignment, normalization, stage mapping, and sequence generation.
- Writes record and sequence NPZ files atomically with QC, provenance, completion markers, and structured failures.
- Rejects input/output overlap, unrelated non-empty output directories, and incompatible resume contracts.

HDF5 readers are optional:

```bash
python -m pip install 'sleep-kit-psg[hdf5]'
```

## Task-oriented documentation

| Task | Guide |
|---|---|
| Install and run the first dataset | [Getting started](docs/getting_started.md) |
| Use every CLI command and exit code | [CLI reference](docs/cli.md) |
| Call the typed Python interface | [Python API](docs/python_api.md) |
| Choose or write a dataset profile | [Dataset profiles](docs/dataset_profiles.md) |
| Process one public Sleep-EDF record | [Public-data tutorial](docs/tutorial_sleep_edf.md) |
| Load sequences for a downstream model | [Downstream loading](docs/downstream_loading.md) |
| Read array shapes and provenance fields | [Output format](docs/output_format.md) |
| Interpret tests and real-data evidence | [Validation](docs/validation.md) |
| Migrate an older integration | [Migration](MIGRATION.md) |
| Diagnose common failures | [FAQ](docs/faq.md) |

The distribution name is `sleep-kit-psg`, the Python import is `sleep_kit`, and the command is `sleepkit-psg`. These are the only names to use in new integrations.

## Development

```bash
git clone https://github.com/XingXingYuoos/PSGPrep.git sleepkit-psg
cd sleepkit-psg
python -m pip install -e '.[dev]'
python scripts/release_check.py
```

Scientific behavior changes need a synthetic regression test and a precise evidence boundary. Do not submit recordings, annotations, clinical data, participant identifiers, credentials, salts, or private paths. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full gate.

Use [CITATION.cff](CITATION.cff) when citing the software and cite each source dataset separately. SleepKit PSG is licensed under [Apache-2.0](LICENSE); that license does not cover input datasets.
