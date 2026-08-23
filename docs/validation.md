# Validation and release evidence

## Local software gate

Run these commands from a clean candidate checkout with its development dependencies installed:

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

`release_check.py` performs source syntax, privacy, generated-file, required-file, version, profile, unit-test, and executable-example checks. It does not claim to run Ruff or Mypy itself; those remain explicit commands.

`audit_artifacts.py` requires exactly the candidate wheel and sdist. It rejects unsafe member paths, links, caches, raw PSG/NumPy data, credential patterns, personal absolute paths, and files over 5 MiB. It also compares runtime files in the wheel with `src/` byte for byte and requires all 22 profile YAML files plus the installed demo module.

## Clean-wheel install

Create another virtual environment outside the repository and install the exact wheel, not the source tree:

```bash
python -m venv /tmp/sleepkit-wheel-check
/tmp/sleepkit-wheel-check/bin/python -m pip install candidate-dist/sleep_kit_psg-2.1.1-py3-none-any.whl
cd /tmp
/tmp/sleepkit-wheel-check/bin/sleepkit-psg demo --output wheel-demo
/tmp/sleepkit-wheel-check/bin/python /path/to/checkout/examples/load_sequences.py wheel-demo --batch-size 1
/tmp/sleepkit-wheel-check/bin/python -m pip check
```

Use the equivalent `Scripts` paths on Windows. Confirm `sleep_kit.__file__` resolves under that environment's `site-packages`, `importlib.metadata.version("sleep-kit-psg")` is `2.1.1`, all profiles load, and the compatibility entry points show deprecation warnings.

## CI matrix

The candidate workflow declares CPython 3.10, 3.11, 3.12, 3.13, and 3.14 on GitHub-hosted Ubuntu and Windows. Each combination runs unit tests, executable examples, and the installed demo. A separate job runs Ruff, Mypy, the release audit, external link checks, PEP 517 build, Twine metadata checks, wheel-content checks, and the artifact audit.

Workflow configuration is not test evidence. A version/operating-system pair becomes release evidence only after the remote job passes at the reviewed commit and tag.

## Output validation

```bash
sleepkit-psg validate --output-root <run>
```

The validator opens NPZ files with `allow_pickle=False` and checks array ranks, dtype, epoch alignment, channel metadata, finite values, label domain, and JSON metadata. It reports all readable failures and returns exit `1` for an invalid run.

## Real-data evidence

The 2.1.1 candidate reran one public Sleep-EDF cassette record, `SC4001`, through download, pairing, preprocessing, and validation. It produced 841 epochs and 42 sequences with no unmatched files or structural errors. See the [executed tutorial](tutorial_sleep_edf.md).

Historical evidence for the other bounded profiles remains one deterministically selected real record per profile from the 2026-08-17 audit. It was not a full-dataset run. Exactly 18 profiles are `bounded-smoke-tested`; `dcsm`, `dod`, `mass13`, and `wsc` remain `migrated-unverified`.

## What a green gate does not prove

Software checks do not establish data-use permission, ethics approval, complete cohort pairing, montage correctness, annotation quality, clinical validity, model accuracy, or leakage-free subject splits. A study still needs representative waveform and spectral review, hypnogram comparison, channel/reference confirmation, failure accounting, and participant-level partition checks.
