# Release checklist

This repository publishes the existing `sleep-kit-psg` PyPI project from the `lijinyang439-arch/PSGPrep` GitHub repository. Do not create another similarly named PyPI project and do not reuse a version that already exists on either service.

## Identity gate

Immediately before every commit, push, tag, GitHub Release, or PyPI upload, verify:

```bash
pwd
git status --short --branch
git branch --show-current
git remote -v
python -c 'import pathlib, tomllib; p=tomllib.loads(pathlib.Path("pyproject.toml").read_text()); print(p["project"]["name"], p["project"]["version"])'
```

Expected release identity:

- directory: the repository root containing this `pyproject.toml`
- branch: `main`
- remote: `https://github.com/lijinyang439-arch/PSGPrep.git`
- distribution: `sleep-kit-psg`
- version: `2.1.0`
- tag: `v2.1.0`
- PyPI project: `https://pypi.org/project/sleep-kit-psg/`

Stop the corresponding external operation if any value differs.

## Verification gate

Run the commands in [CONTRIBUTING.md](CONTRIBUTING.md), inspect both archives, and install the wheel in a newly created virtual environment outside the source tree. Verify imports, `importlib.metadata.version("sleep-kit-psg")`, the README synthetic example, `sleepkit-psg --help`, all CLI workflows, and the deprecated compatibility entry points.

If this release was assembled from a separate read-only source checkout, confirm that checkout remains clean as a separate local gate.

## Publication order

1. Commit the verified source on `main`.
2. Push `main` and confirm remote CI succeeds.
3. Create and push annotated tag `v2.1.0` at that exact commit.
4. Create one GitHub Release from the tag and attach the verified wheel and sdist.
5. Run `twine check dist/*` again and upload exactly those artifacts to the existing PyPI project.
6. Query GitHub and PyPI independently to confirm the published tag, hashes, metadata, and links.

Never rebuild between GitHub and PyPI publication: both services must receive byte-identical verified artifacts.
