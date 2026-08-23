# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [2.1.0] - 2026-08-23

### Added

- Workflow-oriented `sleep_kit.preprocess`, `scan`, `list_profiles`, and typed report APIs.
- Canonical `sleepkit-psg` CLI with explicit logging, target-rate override, JSON output, and stable exit codes.
- Safe transitional wrappers for SleepKit PSG 1.x (`fast_preprocess`, `sleepkit-process`) and PSGPrep 2.0 (`psgprep`).
- Tests for public API path types, parameter errors, output ownership, channel order, sampling-rate overrides, parallel batch failures, compatibility imports, CLI execution, and corrupt outputs.
- Executable synthetic quickstart and automated README workflow verification.

### Changed

- Consolidated PSGPrep into the existing `sleep-kit-psg` PyPI project and canonical `sleep_kit` namespace.
- Preserved user-requested channel order and included target sampling frequency in the processing-contract hash.
- Reworked metadata, dependency extras, bilingual documentation, migration guidance, CI, and release checks for the `2.1.0` product release.
- Returned typed `RunSummary` and `ValidationReport` objects while retaining mapping-style access used by PSGPrep 2.0.

### Fixed

- Restored profile-resource imports on the declared minimum Python 3.10 runtime.
- Made mypy follow each CI matrix interpreter so current NumPy stubs remain compatible,
  and updated GitHub's checkout/setup actions to their Node 24 releases.
- Prevented the release audit from creating bytecode caches in the source tree.
- Allowed only Git-ignored editable-install metadata during source audits while continuing
  to reject unexpected generated directories.
- Extended release secret scanning to cover fine-grained GitHub token formats.
- Rejected unrelated non-empty output directories and all input/output directory overlap.
- Made multi-worker failure collection complete and required one worker for deterministic fail-fast behavior.
- Removed stale legacy NPY files after a successful overwrite.
- Added validation for duplicate channel requests, target rate, sequence length, line frequency, epoch mismatch, stage-count thresholds, and explicit profile paths.

### Removed

- The broken `sleepkit-analyze` entry point, generated distributions, egg metadata, and the silent/fuzzy 1.x implementation.

## [2.0.0] - 2026-08-17

### Added

- Installable `psgprep` package and command-line interface.
- Safe YAML dataset profiles with explicit validation status.
- Deterministic PSG/annotation discovery using named regex groups.
- Auditable channel selection, reference subtraction, and source-label provenance.
- Canonical W/N1/N2/N3/REM/UNKNOWN annotation readers.
- Filtering, polyphase resampling, epoch alignment, optional normalization, and QC.
- Atomic NPZ output, legacy NPY compatibility, run manifests, provenance, and validation.
- Optional HMAC-based identifier pseudonymization.
- Processing-contract hashes that prevent incompatible runs from sharing an output directory.
- Unit tests, release audit, bilingual documentation, and CI.
- Bounded real-record smoke validation for 18 of 22 migrated profiles.

### Changed

- Replaced dataset-specific executable scripts and hard-coded paths with reusable profiles.
- Changed the default normalization from whole-recording z-score to `none`; normalization is now explicit.
- Replaced silent exception handling with per-record structured errors.

### Removed

- Bundled bytecode, editor state, copied third-party EDF reader code, and private/local paths.
