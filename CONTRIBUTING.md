# Contributing

Contributions should be small enough to review and explicit about what was tested.

## Before opening a change

For a dataset profile, state the exact dataset release, files or records inspected, channel and reference semantics, scoring standard, timing assumptions, and unresolved cases. For a software defect, provide a synthetic reproducer whenever possible.

Never commit recordings, annotations, clinical tables, participant identifiers, credentials, salts, controlled links, or private absolute paths.

## Development setup

```bash
python -m venv .venv
python -m pip install -e '.[dev]'
```

Use `sleep_kit` in Python and `sleepkit-psg` at the command line. Compatibility names are not accepted in new examples.

## Required local gate

```bash
ruff format --no-cache --check .
ruff check --no-cache .
mypy --no-incremental --cache-dir=/tmp/sleepkit-mypy-cache
python -m unittest discover -s tests -v
python scripts/verify_examples.py
python scripts/release_check.py
python scripts/check_links.py --external
python -m build --outdir candidate-dist
python -m twine check candidate-dist/*
check-wheel-contents candidate-dist/*.whl
python scripts/audit_artifacts.py candidate-dist
```

Delete generated build directories before rerunning the source audit. Install the exact wheel in a new environment outside the checkout and run the documented demo and downstream loader.

## Scientific changes

Do not silently broaden channel matching, infer labels from another dataset, or truncate arbitrary signal/annotation differences. Changes to labels, montage, reference subtraction, filters, resampling, alignment, normalization, exclusion, identifier grouping, or output shape require:

1. an explicit profile or API contract change;
2. a minimal synthetic regression test;
3. an updated task document and migration note when behavior changes;
4. a precise real-data evidence boundary, including failures and count units.

A successful YAML load or one-record run does not justify a full-dataset validation status.

## Pull request notes

Explain observable behavior, affected files, compatibility impact, and every command actually run. Mark unrun platforms and unavailable datasets as unverified. Do not claim zero errors or scientific validity from the software test suite.
