# Contributing

Contributions are welcome, especially new dataset profiles, parser tests, and fixes backed by de-identified evidence.

1. Open an issue describing the dataset release, file types, scoring standard, channel semantics, and what was actually verified.
2. Add or modify a YAML profile. Never add raw PSG, annotations, clinical tables, credentials, absolute local paths, or real private identifiers.
3. Add a minimal synthetic regression test. A profile may become `locally-verified` only after header, pairing, annotation, alignment, and output checks on the stated release.
4. Run the complete local gate:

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

5. Explain any change to label semantics, montage/reference derivation, epoch alignment, filtering, or exclusion rules in the pull request.

Do not silently broaden fuzzy channel matching or truncate arbitrary signal/label differences. Scientific policy changes require explicit configuration and documentation.
