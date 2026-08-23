# Repository and package settings to apply manually

These settings are not changed by the source patch. Apply them only after reviewing the candidate.

## GitHub repository identity

- Repository: `lijinyang439-arch/PSGPrep` (do not rename as part of 2.1.1).
- Description: `Prepare PSG/EDF recordings and hypnograms as validated NumPy datasets for sleep-staging research.`
- Homepage: `https://pypi.org/project/sleep-kit-psg/`
- Topics: `psg`, `polysomnography`, `edf`, `sleep-staging`, `hypnogram`, `eeg`, `mne-python`, `nsrr`, `dataset-preparation`, `reproducibility`.
- Social preview: upload `assets/sleepkit-psg-social-preview.png` after visually reviewing it.

The repository URL retains its existing historical name. Product copy, distribution metadata, imports, and commands use SleepKit PSG.

## Missing Issue label

The public API returned 404 for `dataset-profile` on 2026-08-23. Create it once:

```bash
gh label create dataset-profile \
  --repo lijinyang439-arch/PSGPrep \
  --color 0E8A16 \
  --description "New or corrected dataset profile with an explicit evidence boundary"
```

Do not run this command if the label has since been created. The repository's profile request form already references this exact label.

## Discussions

Enable GitHub Discussions if it is currently disabled. Review and publish the three local drafts under `community/discussions/` as Welcome, Q&A, and Dataset validation topics. Review `community/good-first-issues.md` before opening any issue; the drafts may need adjustment after 2.1.1 lands.

## Protected PyPI environment

Create a GitHub Actions environment named exactly `pypi`.

- Limit deployment branches/tags to protected release tags matching the repository's release policy.
- Add required reviewers if another maintainer can review releases.
- Store no PyPI password or API token; Trusted Publishing uses OIDC.

## PyPI Trusted Publisher

In the existing `sleep-kit-psg` PyPI project, add one GitHub publisher with:

| Field | Value |
|---|---|
| Owner | `lijinyang439-arch` |
| Repository | `PSGPrep` |
| Workflow | `release.yml` |
| Environment | `pypi` |

Do not create a new PyPI project. After configuration, a matching version tag triggers `.github/workflows/release.yml`; only its PyPI job receives `id-token: write`.

## Metadata publication

The updated description, keywords, classifiers, and Project URLs reach PyPI only when 2.1.1 is published. GitHub description, topics, Discussions, labels, environment protection, and social preview remain separate manual settings.
