# GitHub publication checklist

The source archive is intended to be extracted before publication; do not upload the ZIP as the only repository file.

## Before publishing

1. Confirm the author name in `pyproject.toml`, `CITATION.cff`, and `NOTICE`.
2. Publish version `2.0.0` to the standalone `lijinyang439-arch/PSGPrep` repository; preserve the legacy repository and its history.
3. Read `VALIDATION_REPORT.md`. Do not promote `migrated-unverified` or `bounded-smoke-tested` profiles without additional evidence.
4. Run `python scripts/release_check.py` and `python -m build` in the extracted directory.
5. Inspect `git status` so raw data, outputs, salts, credentials, editor files, and build products are not committed.

## Example publication commands

For a new empty remote repository:

```bash
git init
git add .
git commit -m "Release PSGPrep 2.0.0"
git branch -M main
git remote add origin https://github.com/lijinyang439-arch/PSGPrep.git
git push -u origin main
```

For the existing `PSG_data_prepare` repository, create a review branch first and preserve its history:

```bash
git switch -c psgprep-2.0.0
git add .
git commit -m "Release PSGPrep 2.0.0"
git push -u origin psgprep-2.0.0
```

Open a pull request, let CI pass, then create a `v2.0.0` release. Publishing, authorship, and scientific claims remain maintainer decisions.
