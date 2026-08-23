# Getting started

## Install

SleepKit PSG 2.1.1 supports CPython 3.10 through 3.14. Start in a new virtual environment:

```bash
python -m venv .venv
```

Activate it with `.venv/bin/activate` on Linux or macOS, or `.venv\Scripts\activate` on Windows. Then install the package:

```bash
python -m pip install sleep-kit-psg
```

The core install includes NumPy, SciPy, MNE, and PyYAML. Install `sleep-kit-psg[hdf5]` only for profiles whose signal or annotation reader is HDF5.

## Check the installation offline

Run the packaged demo from any directory:

```bash
sleepkit-psg demo --output sleepkit-demo
```

It generates one deterministic EEG/EOG record in an operating-system temporary directory, preprocesses it, writes 20 epochs and one sequence, validates the NPZ files with `allow_pickle=False`, and removes the temporary input. No network call is made.

The destination follows the same ownership rules as real processing. Use a new path for a second run. SleepKit PSG will not silently replace an unrelated or differently configured output directory.

## Inspect a profile and pairing

List built-in profiles and their evidence status:

```bash
sleepkit-psg profiles
sleepkit-psg show-profile sleep_edf_cassette
```

Before preprocessing a dataset, scan the exact roots you intend to use:

```bash
sleepkit-psg scan \
  --profile sleep_edf_cassette \
  --input-root /path/to/sleep-edf \
  --details
```

Review paired records, unmatched paths, and the profile's `subject_regex`. Do not proceed merely because at least one pair was found.

## Process and validate

```bash
sleepkit-psg preprocess \
  --profile sleep_edf_cassette \
  --input-root /path/to/sleep-edf \
  --output-root outputs/sleep-edf \
  --channels Fpz-Cz EOG-horizontal

sleepkit-psg validate --output-root outputs/sleep-edf
```

The processing command returns `0` only when every selected record succeeds. Record failures are written to `errors.jsonl`; `manifest.jsonl` includes successful, skipped, and failed records. Validation checks file structure, shapes, dtypes, finite signal values, label domain, and metadata consistency.

Next, read the [public Sleep-EDF tutorial](tutorial_sleep_edf.md) or the [CLI reference](cli.md).
