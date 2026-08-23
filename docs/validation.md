# Validation and release audit

## Local checks

```bash
ruff format --no-cache --check .
ruff check --no-cache .
mypy --no-incremental --cache-dir=/tmp/sleepkit-mypy-cache
python -m unittest discover -s tests -v
python scripts/verify_examples.py
python scripts/release_check.py
python -m build
twine check dist/*
check-wheel-contents dist/*.whl
```

The release check performs:

- Python formatting, linting, and static type checks;
- Python syntax compilation without generating bytecode;
- safe loading and schema validation of every built-in profile and example profile;
- all `unittest` tests, including a synthetic end-to-end pipeline;
- scans for bytecode, editor state, build products, raw-data extensions, private-network paths, common local absolute paths, and dynamic `eval` use;
- executable README API/CLI examples;
- required release-file and version-consistency checks.

`python -m build` then verifies the source distribution and wheel. Inspect both archives before release.

## Output validation

```bash
sleepkit-psg validate --output-root <run>
```

The validator opens NPZ files with `allow_pickle=False` and checks array ranks, dtype, epoch alignment, channel metadata, finite values, label domain, and JSON metadata.

This does not replace scientific validation. Also inspect:

- representative raw and processed traces;
- channel polarity and reference operations;
- spectra before/after filters;
- label histograms and hypnograms;
- UNKNOWN and dropped-sequence counts;
- per-dataset and per-centre failures;
- participant-level split integrity.

## Release boundary

A green software audit means the package is internally consistent. It does not certify data-use permission, ethics approval, dataset completeness, scoring quality, clinical-variable definitions, or model validity.
