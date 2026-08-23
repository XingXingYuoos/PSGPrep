# Release 2.1.1

This repository publishes the existing `sleep-kit-psg` project. The release workflow uses PyPI Trusted Publishing; it contains no PyPI token and builds distributions once.

## One-time settings

Complete the protected GitHub environment and PyPI publisher fields in [docs/repository_settings.md](docs/repository_settings.md). The workflow identity must be owner `lijinyang439-arch`, repository `PSGPrep`, workflow `release.yml`, and environment `pypi`.

## Identity gate

Immediately before a commit, push, tag, or release, run:

```bash
pwd -P
git status --short --branch
git branch --show-current
git remote -v
python -c 'import pathlib, tomllib; p=tomllib.loads(pathlib.Path("pyproject.toml").read_text()); print(p["project"]["name"], p["project"]["version"])'
```

For this candidate the expected values are:

- repository root: the reviewed checkout returned by `git rev-parse --show-toplevel`;
- branch: `main`;
- remote: `https://github.com/lijinyang439-arch/PSGPrep.git`;
- distribution: `sleep-kit-psg`;
- version: `2.1.1`;
- tag: `v2.1.1`.

Stop before the external operation if any identity differs. Never reuse an existing version or create a similar PyPI project.

## Local gate

Run every command in [docs/validation.md](docs/validation.md). Build into a new empty directory, audit exactly one wheel and one sdist, and install the wheel in a new virtual environment outside the checkout. Confirm imports come from `site-packages`, then run the README demo and downstream loader from outside the source directory.

## Publication gate

1. Review the complete diff and update `VALIDATION_REPORT.md` with only actual results.
2. Commit on `main` and push only after explicit maintainer confirmation.
3. Wait for all Ubuntu/Windows and Python-version CI jobs to pass.
4. Create and push annotated tag `v2.1.1` at the reviewed commit only after explicit confirmation.
5. The tag starts `release.yml`. Its verification matrix must pass before the build job runs.
6. The build job creates wheel and sdist once, checks them, and stores one Actions artifact.
7. The GitHub Release job attaches those exact files. Only then may the protected `pypi` job publish the same artifact with OIDC.
8. Compare GitHub and PyPI filenames, sizes, and SHA-256 values, then install `sleep-kit-psg==2.1.1` from PyPI in another clean environment.

Do not rebuild between publication targets. Do not enable `skip-existing`; a duplicate version should fail visibly.
