# FAQ and limits

## Why did `scan` find no pairs?

Use `--details` and compare the reported paths with the profile's signal glob, annotation glob, and named `record_id` groups. Point roots at the expected directory level. SleepKit PSG does not fall back to fuzzy substring pairing.

## Why did one record fail?

Start with `errors.jsonl` and the matching manifest row. Check raw channel labels, reference semantics, physical units, sampling rate, annotation labels, epoch duration, and configured alignment tolerance. Failures are retained so a dataset does not appear cleaner than the actual run.

## Can I reuse an output directory?

A completed record resumes by default when package version, profile digest, channel order, sampling rate, normalization, sequence length, output format, and ID-salt fingerprint match. Any contract change requires a new destination. A non-empty directory without SleepKit PSG provenance is rejected.

## Does `--overwrite` replace any directory?

No. It only reprocesses records inside an output directory already owned by the same processing contract. It does not bypass overlap or ownership checks.

## Does the package score sleep?

No. It prepares recordings and existing hypnograms. It does not include a staging model or diagnostic decision rule.

## Are all built-in profiles validated on full datasets?

No. Eighteen profiles have historical one-record smoke evidence against named local snapshots. Four profiles are migrated but unverified. No profile has a full-dataset guarantee, and dataset releases may change headers, labels, or file layouts.

## What does output validation prove?

It checks archive safety, array rank, dtype, finite values, epoch alignment, labels, channel metadata, and JSON fields. It does not prove montage correctness, clinical validity, scoring agreement, data-use permission, or model validity.

## Is identifier hashing anonymization?

No. It is keyed pseudonymization. Source data, manifests, rare events, and downstream joins can still carry disclosure risk. Follow the dataset agreement and your institutional process.

## Which Python and operating systems are tested?

The 2.1.1 candidate declares CPython 3.10 through 3.14. CI is configured for each version on current GitHub-hosted Ubuntu and Windows runners. A platform/version is considered verified for the release only after that tagged workflow succeeds; see [VALIDATION_REPORT.md](../VALIDATION_REPORT.md) for actual results.
