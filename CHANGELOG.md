# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
