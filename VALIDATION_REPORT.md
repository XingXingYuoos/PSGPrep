# Validation report: SleepKit PSG 2.1.1 candidate

Date: 2026-08-23 (Asia/Shanghai)

## Release identity

- Distribution: `sleep-kit-psg`
- Version: `2.1.1`
- Python import: `sleep_kit`
- Command: `sleepkit-psg`
- Compatibility import and commands: `psgprep`, `psgprep`, `sleepkit-process`
- Candidate branch: `main`
- Reviewed remote: `https://github.com/lijinyang439-arch/PSGPrep.git`
- License: Apache-2.0

All candidate changes were made in the designated release checkout. The separate
source checkout was used read-only and remained clean. No commit, push, tag,
GitHub Release, PyPI upload, repository setting, label, Discussion, issue, or
community post was created during this candidate audit.

## Candidate changes under test

The 2.1.1 candidate replaces process-wide CLI logging configuration with
invocation-scoped handlers on the `sleep_kit` logger. It removes and closes only
handlers created by that invocation, then restores the package logger's previous
level, propagation, and disabled state. It does not mutate the root logger.

The installed command now includes an offline workflow:

```bash
sleepkit-psg demo --output sleepkit-demo
```

The command generates deterministic EEG/EOG input locally, processes 20 epochs
into one sequence, independently validates the output, and succeeds only when
both preprocessing and validation succeed.

## Local software matrix

The following Linux environments were created outside the source directory.
User site-packages were disabled for installation checks and test execution.
Each environment loaded the editable candidate from the reviewed checkout and
reported distribution and package version 2.1.1.

| CPython | NumPy | SciPy | MNE | h5py | Unit tests | Executable workflows | Installed CLI demo | `pip check` |
|---|---|---|---|---|---|---|---|---|
| 3.10.20 | 2.2.6 | 1.15.3 | 1.12.1 | 3.16.0 | 41 passed, 1 Windows-only skipped | passed | passed | passed |
| 3.11.15 | 2.4.6 | 1.17.1 | 1.12.1 | 3.16.0 | 41 passed, 1 Windows-only skipped | passed | passed | passed |
| 3.12.13 | 2.5.2 | 1.18.1 | 1.12.1 | 3.16.0 | 41 passed, 1 Windows-only skipped | passed | passed | passed |
| 3.13.15 | 2.5.2 | 1.18.1 | 1.12.1 | 3.16.0 | 41 passed, 1 Windows-only skipped | passed | passed | passed |
| 3.14.7 | 2.5.2 | 1.18.1 | 1.12.1 | 3.16.0 | 41 passed, 1 Windows-only skipped | passed | passed | passed |

`scripts/verify_examples.py` executed the Python API workflow, CLI workflow,
offline demo, and downstream loader in every listed interpreter. The command
entry point also ran the demo separately in every interpreter and produced one
record, 20 epochs, one sequence, and a valid output report.

The parallel-batch test needs local worker-process communication. It was run in
the permitted host environment because the application sandbox blocks that
operating-system facility on Python 3.14. The same 3.14 suite passed there.

## Local quality and package gate

The candidate gate completed these checks:

- Ruff 0.16.4 formatting and lint checks;
- Mypy 2.3.1 over both public and compatibility packages;
- source release audit, including the fixed 18-profile and 4-profile evidence boundary;
- executable examples and offline demo;
- local and external Markdown link checks;
- workflow YAML parsing and `actionlint` 1.7.12;
- isolated PEP 517 wheel and sdist build;
- Twine metadata rendering and wheel-content checks;
- archive path, size, credential, private-path, raw-data, and source-parity audit;
- fresh installation of the exact candidate wheel outside the checkout;
- installed import, version, profiles, README demo, downstream loader, canonical
  CLI, deprecated entry points, error exit codes, and `pip check`.

The exact final archive names and SHA256 digests are recorded with the release
handoff rather than embedded here, so this report does not create a checksum
cycle inside the source distribution.

## Public real-record run

One public Sleep-EDF Expanded cassette record was rerun for this candidate:

- signal: `SC4001E0-PSG.edf`;
- annotation: `SC4001EC-Hypnogram.edf`;
- pairing: 1 pair, 0 unmatched signals, 0 unmatched annotations;
- output: 841 epochs and 42 sequences;
- record array: `float32 [841, 2, 3000]`;
- structural validation: passed.

This is evidence for those two named files and that one processing run. It is
not evidence that every cassette record, header, channel, or annotation is
correct. The commands and observed output are in
[`docs/tutorial_sleep_edf.md`](docs/tutorial_sleep_edf.md).

## Reproducible engineering baseline

The synthetic preprocessing benchmark ran eight records, one worker, and five
timed repetitions on the documented shared Linux host. Durations were
0.436790, 0.445660, 0.426400, 0.427417, and 0.414244 seconds. The median was
0.427417 seconds, or 18.717104 records per second. Every run processed 160
epochs and passed structural output validation.

This is a regression reference for the documented environment. It is not an EDF
decoder benchmark, a hardware-independent throughput claim, or a model-accuracy
result. See [`docs/performance_baseline.md`](docs/performance_baseline.md).

## Historical bounded profile evidence

The following evidence was recorded on 2026-08-17. It was not rerun in full for
2.1.1. Counts are recording files and recording-annotation pairs, not
participants. Each smoke test processed the first deterministically sorted pair
and validated its NPZ artifact with `allow_pickle=False`; it was not a
full-dataset run.

| Profile | Signal files | Paired records | Unmatched signals | Unmatched annotations | Smoke epochs |
|---|---:|---:|---:|---:|---:|
| `abc` | 132 | 131 | 1 | 0 | 1,027 |
| `ccshs` | 515 | 515 | 0 | 0 | 1,374 |
| `cfs` | 730 | 730 | 0 | 0 | 1,257 |
| `hmc` | 152 | 150 | 2 | 2 | 854 |
| `homepap` | 414 | 247 | 167 | 0 | 862 |
| `isruc` | 126 | 126 | 0 | 0 | 880 |
| `mesa` | 2,055 | 2,055 | 0 | 1 | 1,439 |
| `mnc` | 1,438 | 929 | 509 | 0 | 2,152 |
| `mros1` | 2,905 | 2,905 | 0 | 1 | 1,050 |
| `mros2` | 1,026 | 1,026 | 0 | 0 | 1,558 |
| `nchsdb` | 3,984 | 3,984 | 0 | 0 | 976 |
| `physionet2018` | 994 | 994 | 0 | 0 | 845 |
| `shhs1` | 5,793 | 5,793 | 0 | 0 | 1,084 |
| `shhs2` | 2,651 | 2,651 | 0 | 0 | 1,543 |
| `sleep_edf_cassette` | 153 | 153 | 0 | 0 | 841 |
| `sleep_edf_telemetry` | 44 | 44 | 0 | 0 | 1,092 |
| `sof` | 453 | 453 | 0 | 0 | 840 |
| `stages` | 2,055 | 1,766 | 289 | 278 | 1,027 |

Exactly 18 profiles therefore retain `bounded-smoke-tested` status. `dcsm`,
`dod`, `mass13`, and `wsc` remain `migrated-unverified` because no accessible
matching real record was validated in that audit.

## Not yet verified

- Windows behavior, including immediate deletion of the CLI log file, has a
  dedicated regression test but has not yet passed on a Windows runner for this
  unpushed candidate.
- Ubuntu and Windows GitHub Actions matrices are configuration until they run
  against the reviewed commit; workflow syntax checks are not OS test evidence.
- Installation of version 2.1.1 directly from PyPI cannot be tested before that
  version is published. The exact locally built wheel was tested instead.
- No macOS run was performed, and macOS is not part of the declared CI matrix.
- No complete PSG dataset was processed for this candidate.
- The four `migrated-unverified` profiles were not tested on real records.
- The fresh base-wheel check did not exercise optional HDF5 processing; h5py was
  exercised in the development matrix.
- Clinical correctness, scoring quality, montage semantics, channel polarity,
  signal units, unusual headers, spectra, cohort completeness, data-use
  permission, and participant-level split integrity require study-specific
  review.

SleepKit PSG is research preprocessing software, not a medical device or a
diagnostic system.
