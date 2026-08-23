# Validation report: SleepKit PSG 2.1.0

Date: 2026-08-23 (Asia/Shanghai)

## Release identity

- Distribution: `sleep-kit-psg`
- Version: `2.1.0`
- Canonical package and command: `sleep_kit`, `sleepkit-psg`
- Compatibility package and commands: `psgprep`, `psgprep`, `sleepkit-process`
- Source branch and remote: `main`,
  `https://github.com/lijinyang439-arch/PSGPrep.git`
- License: Apache-2.0

The separate `PSGPrep` source checkout was read-only during this upgrade and remained
clean. Release changes were made only in the designated `sleep_kit_project` checkout.

## Current 2.1.0 software verification

### Source checks

The following checks completed successfully against the 2.1.0 source:

- Ruff 0.16.4 formatting check: 44 files already formatted.
- Ruff 0.16.4 lint check: no findings.
- Mypy 2.3.1: no issues in 19 source files.
- Test suite: 38 tests and 10 subtests passed.
- Executable README verification: Python API and CLI workflows passed.
- Release audit: valid; 19 source files and 22 built-in profiles; no errors.
- Git whitespace check: no errors.

The source-test environment used Python 3.12.9, NumPy 2.0.2, SciPy 1.16.3,
MNE 1.11.0, and PyYAML 6.0.3. The test import path was asserted to resolve to
the target checkout and report version 2.1.0.

### Build and archive checks

An isolated PEP 517 build produced:

- `sleep_kit_psg-2.1.0-py3-none-any.whl`
- `sleep_kit_psg-2.1.0.tar.gz`

`twine check` passed both files. `check-wheel-contents` passed with the two
declared top-level packages, `sleep_kit` and the intentional `psgprep`
compatibility layer. The wheel contained 49 files and all 22 YAML profiles;
the sdist contained 82 files. Extracted runtime files matched `src/`
byte-for-byte.

Archive member and extracted-content scans found no bytecode/cache directories,
Git metadata, raw PSG or generated NumPy data, private keys, PyPI/GitHub token
patterns, or developer-specific absolute paths. The largest sdist member was
the 1280 x 640 project preview PNG.

### Fresh wheel installation

The wheel was installed with declared dependencies into a newly created virtual
environment that did not expose user site-packages. Verification used:

- Python 3.12.9
- NumPy 2.5.2
- SciPy 1.18.1
- MNE 1.12.1
- PyYAML 6.0.3

`pip check` reported no broken requirements. Both package and distribution
versions reported 2.1.0, and all 22 profiles loaded. The canonical CLI,
`python -m sleep_kit`, deprecated `psgprep` CLI/import, and
`sleepkit-process` help all executed successfully.

The README synthetic workflow processed one record into 20 epochs and one
sequence, then passed installed-CLI validation. The automated README API and
CLI workflows also passed from outside the source directory. An invalid profile
returned the documented exit code 2. Generated provenance did not expose the
source checkout path.

The base environment intentionally had no `h5py`; core imports and profile
loading still passed. HDF5 processing requires the documented `[hdf5]` extra.

## Historical bounded real-data evidence

The following evidence was recorded for PSGPrep 2.0 on 2026-08-17 and is
preserved to explain profile status. It was **not rerun for the 2.1.0 packaging
upgrade**. Counts are recording files and recording-annotation pairs, not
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

`dcsm`, `dod`, `mass13`, and `wsc` remain
`migrated-unverified` because no accessible matching source was validated in
that bounded audit.

## Unverified boundaries

- No complete dataset was processed for this release.
- The four `migrated-unverified` profiles were not tested on real records.
- Optional HDF5 readers were not exercised in the fresh base-install check.
- Python 3.10, Python 3.11, non-Linux platforms, and remote CI are not locally
  verified by this report.
- Clinical correctness, dataset permissions, scoring quality, channel polarity,
  spectra, unusual headers, and participant split integrity require
  study-specific review.

SleepKit PSG is research preprocessing software, not a medical device or a
diagnostic system.
