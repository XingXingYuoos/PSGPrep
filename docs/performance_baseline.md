# Reproducible preprocessing baseline

This benchmark measures the package's deterministic NPZ preprocessing path. It is an engineering regression baseline, not a sleep-staging accuracy result and not an EDF decoding benchmark.

## Run it

From an installed development checkout:

```bash
python benchmarks/preprocess_synthetic.py --records 8 --workers 1 --runs 5
```

Each run creates eight 20-epoch EEG/EOG inputs before timing begins. The timed section includes discovery, NPZ reading, channel resolution, filtering, epoching, sequence creation, compressed output, manifests, and validation inputs. Input generation and dependency installation are excluded. A new temporary output is used for each sample.

The JSON result records all five durations, their median, package and dependency versions, Python, platform, record count, worker count, processed epochs, and validation status. Compare results only when those fields and the machine allocation are equivalent.

## Candidate 2.1.1 reference

Measured on 2026-08-23:

- Linux 5.15 x86-64, glibc 2.35;
- Intel Xeon Platinum 8368Q at 2.60 GHz;
- shared two-socket host with 152 logical CPUs, without exclusive CPU reservation;
- Python 3.12.9, NumPy 2.5.2, SciPy 1.18.1, MNE 1.12.1;
- SleepKit PSG 2.1.1 candidate, one worker.

```json
{
  "epochs_per_run": 160,
  "median_records_per_second": 18.717104,
  "median_seconds": 0.427417,
  "processed_records_per_run": 8,
  "records": 8,
  "runs": 5,
  "samples_seconds": [
    0.43679,
    0.44566,
    0.4264,
    0.427417,
    0.414244
  ],
  "valid": true,
  "workers": 1
}
```

Every run processed all eight records and 160 epochs, and its output passed structural validation. Because the host was shared and CPU placement was not controlled, this is a regression reference for the stated environment, not a general throughput promise.

## Interpret the number

- The generated NPZ reader avoids EDF parsing, so it cannot predict dataset ingest time.
- Eight short records emphasize process startup and archive-writing overhead.
- Shared CI runners are useful for regression detection, not hardware comparisons.
- Worker scaling depends on storage, compression, record size, and operating-system process startup.
- Scientific equivalence must be checked separately; a faster result is not acceptable if arrays, labels, QC, or provenance change unexpectedly.
