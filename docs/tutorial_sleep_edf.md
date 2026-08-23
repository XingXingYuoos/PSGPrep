# Process one public Sleep-EDF record

This tutorial downloads and preprocesses one recording from the public Sleep-EDF Expanded sleep cassette subset. The source is [PhysioNet Sleep-EDF Expanded 1.0.0](https://physionet.org/content/sleep-edfx/1.0.0/). Review the dataset's citation and license terms on that page before reuse.

The commands below were executed for the 2.1.1 candidate on 2026-08-23 with Python 3.12.9, MNE 1.12.1, NumPy 2.5.2, and SciPy 1.18.1. The download was 46.1 MiB. No downloaded EDF or generated output is stored in this repository.

## 1. Install from a checkout

Until 2.1.1 is published, use a candidate checkout:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

On Windows, activate with `.venv\Scripts\activate`.

## 2. Download subject 0, night 1

The helper calls `mne.datasets.sleep_physionet.age.fetch_data` and reuses MNE's verified cache on later runs:

```bash
python examples/fetch_sleep_edf.py --output sleep-edf-data
```

Observed files:

```json
{
  "dataset": "Sleep-EDF Expanded sleep cassette",
  "files": [
    "physionet-sleep-data/SC4001E0-PSG.edf",
    "physionet-sleep-data/SC4001EC-Hypnogram.edf"
  ],
  "records": 1
}
```

## 3. Inspect pairing

```bash
sleepkit-psg scan \
  --profile sleep_edf_cassette \
  --input-root sleep-edf-data \
  --details \
  --require-complete-pairing
```

The verified run reported one pair, no unmatched signal, and no unmatched annotation. The profile extracts record ID `SC4001` and subject ID `SC400`.

## 4. Preprocess two channels

```bash
sleepkit-psg preprocess \
  --profile sleep_edf_cassette \
  --input-root sleep-edf-data \
  --output-root sleep-edf-output \
  --channels Fpz-Cz EOG-horizontal \
  --workers 1 \
  --require-complete-pairing
```

Observed summary:

```json
{
  "dataset": "sleep_edf_cassette",
  "failed_records": 0,
  "paired_records": 1,
  "processed_records": 1,
  "total_epochs": 841,
  "total_sequences": 42,
  "unmatched_annotations": 0,
  "unmatched_signals": 0,
  "validation_status": "bounded-smoke-tested"
}
```

The record archive contained `x` as `float32 [841, 2, 3000]`, `y` as `int8 [841]`, channels `Fpz-Cz` and `EOG-horizontal`, and sampling rate 100 Hz. Both source channels were selected as already referenced. The canonical stage counts were W 188, N1 58, N2 250, N3/N4 220, REM 125, and UNKNOWN 0.

## 5. Validate and load

```bash
sleepkit-psg validate --output-root sleep-edf-output
python examples/load_sequences.py sleep-edf-output --batch-size 16
```

Validation opened record and sequence archives with `allow_pickle=False` and reported 841 epochs, 42 sequences, and no structural errors.

## Evidence boundary

This run proves that these two named files, the current MNE reader, the packaged cassette profile, the selected channels, preprocessing, output writer, and structural validator worked together once. It does not establish:

- completeness or uniformity of the 153-recording cassette subset;
- correctness of every header, channel, annotation, or subject grouping;
- agreement with an independent hypnogram or signal-processing implementation;
- suitability of the Wake trimming rule for a particular study;
- clinical validity or model performance.

Before using a cohort, scan the full release, inspect every unmatched file, audit channel/reference semantics, compare representative waveforms and hypnograms, and split downstream data by subject.
