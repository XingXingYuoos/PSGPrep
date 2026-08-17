# Validation report

Date: 2026-08-17 (Asia/Shanghai)

## Scope and evidence boundary

This package was rebuilt from the author-provided local PSG preprocessing folder and the public [PSG_data_prepare](https://github.com/XingXingYuoos/PSG_data_prepare) baseline at commit `2f05bec0fd8d3c7db520034327e4110461b2a510` (2025-09-12).

Validation used read-only source data on the local `/public_data` mount. Counts below are **recording files and recording–annotation pairs**, not clinical rows or unique participants. A smoke test means the first deterministically sorted paired record completed the entire pipeline and its NPZ contract passed `allow_pickle=False` validation. It does not mean every signal header or record was processed.

Environment: Python 3.12.9, NumPy 2.0.2, SciPy 1.16.3, MNE 1.11.0, PyYAML 6.0.3, h5py 3.15.1.

Software validation: 25 unit/end-to-end tests passed; 22 built-in profiles and the custom example passed safe schema loading; wheel and source-distribution builds plus an isolated wheel-install CLI smoke test passed.

## Read-only local pairing scan and real-record smoke test

| Profile | Signal files | Paired records | Unmatched signals | Unmatched annotations | Smoke output epochs | Artifact valid |
|---|---:|---:|---:|---:|---:|---|
| `abc` | 132 | 131 | 1 | 0 | 1,027 | yes |
| `ccshs` | 515 | 515 | 0 | 0 | 1,374 | yes |
| `cfs` | 730 | 730 | 0 | 0 | 1,257 | yes |
| `hmc` | 152 | 150 | 2 | 2 | 854 | yes |
| `homepap` | 414 | 247 | 167 | 0 | 862 | yes |
| `isruc` | 126 | 126 | 0 | 0 | 880 | yes |
| `mesa` | 2,055 | 2,055 | 0 | 1 | 1,439 | yes |
| `mnc` | 1,438 | 929 | 509 | 0 | 2,152 | yes |
| `mros1` | 2,905 | 2,905 | 0 | 1 | 1,050 | yes |
| `mros2` | 1,026 | 1,026 | 0 | 0 | 1,558 | yes |
| `nchsdb` | 3,984 | 3,984 | 0 | 0 | 976 | yes |
| `physionet2018` | 994 | 994 | 0 | 0 | 845 | yes |
| `shhs1` | 5,793 | 5,793 | 0 | 0 | 1,084 | yes |
| `shhs2` | 2,651 | 2,651 | 0 | 0 | 1,543 | yes |
| `sleep_edf_cassette` | 153 | 153 | 0 | 0 | 841 | yes |
| `sleep_edf_telemetry` | 44 | 44 | 0 | 0 | 1,092 | yes |
| `sof` | 453 | 453 | 0 | 0 | 840 | yes |
| `stages` | 2,055 | 1,766 | 289 | 278 | 1,027 | yes |

The table is a snapshot of accessible local files on the stated date. Unmatched files are intentionally reported, not deleted or silently ignored. Dataset release/version was not inferred from directory names in this audit.

## Profiles without a real-data smoke test

| Profile | Reason | Status |
|---|---|---|
| `dcsm` | No matching accessible source directory was located in the bounded check. | `migrated-unverified` |
| `dod` | The likely Dreem Open Datasets directory was not readable by this process. | `migrated-unverified` |
| `mass13` | No matching accessible source directory was located in the bounded check. | `migrated-unverified` |
| `wsc` | No matching accessible source directory was located in the bounded check. | `migrated-unverified` |

These statements are bounded local-availability results, not claims that the datasets do not exist elsewhere.

## Defects found and corrected during real-data testing

- Excluded HMC scoring EDF files from the signal glob and preserved unmatched raw/scoring counts.
- Updated EDF-annotation reading for MNE 1.11.
- Added the explicit Sleep-EDF 30-minute Wake boundary and annotation-bounded truncation.
- Added raw-reference alternatives for ABC and HomePAP instead of mislabeled fuzzy matching.
- Added temporary `.edf` aliases for ISRUC `.rec` files without modifying or copying source data.
- Ignored non-stage STAGES CSV rows before parsing clock values.
- Corrected MNC `-nsrr` pairing and made as-recorded, unreferenced selection explicit.
- Narrowed PhysioNet 2018 signal globs so annotation MAT files are not counted as unmatched signals.

## Remaining validation work

- Audit every EDF header and raw channel label per dataset release.
- Stratify smoke tests by visit, centre, channel-layout variant, sampling rate, and known exceptional records.
- Process every paired record and publish aggregate failure/QC counts before claiming a profile is `locally-verified`.
- Visually inspect representative waveforms, polarity, spectra, hypnograms, offsets, and midnight crossings.
- Confirm data-use agreements, scoring standards, release citations, and participant-level split keys independently of this software audit.
