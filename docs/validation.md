# Validation and release audit

## Local checks

```bash
python scripts/release_check.py
python -m build
```

The release check performs:

- Python syntax compilation without generating bytecode;
- safe loading and schema validation of every built-in profile and example profile;
- all `unittest` tests, including a synthetic end-to-end pipeline;
- scans for bytecode, editor state, build products, raw-data extensions, private-network paths, common local absolute paths, and dynamic `eval` use;
- required release-file checks.

`python -m build` then verifies the source distribution and wheel. Inspect both archives before release.

## Output validation

```bash
psgprep validate --output-root <run>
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
