# Good first issue drafts

These are local drafts, not open GitHub issues. Each item is intentionally small enough to review independently.

## Filter `profiles` by validation status

**Labels:** `good first issue`, `cli`, `tests`

Add repeatable `--status` choices to `sleepkit-psg profiles`, preserving current output when the option is absent. Cover text and JSON modes, invalid values, and help text in `tests/test_cli.py`. Update `docs/cli.md`.

Acceptance: stable ordering, no profile loaded more than necessary, Ruff/Mypy/tests pass.

## Validate Markdown anchors in the link checker

**Labels:** `good first issue`, `documentation`, `tooling`

Extend `scripts/check_links.py` so relative links with `#fragments` are checked against GitHub-style heading anchors in the target Markdown file. Add focused tests for duplicate headings, punctuation, Unicode headings, and explicit same-page anchors.

Acceptance: existing links still pass, broken fragments produce source file and target in one error.

## Add an epoch-level downstream loader

**Labels:** `good first issue`, `examples`, `documentation`

Add `examples/load_records.py` beside the sequence loader. Yield bounded epoch batches from `records/*.npz`, verify dtype and channel metadata, and demonstrate it with `sleepkit-psg demo` in `docs/downstream_loading.md`.

Acceptance: no ML framework dependency, `allow_pickle=False`, executable example added to `scripts/verify_examples.py`.

## Export a JSON Schema for dataset profiles

**Labels:** `good first issue`, `profiles`, `tooling`

Create a versioned JSON Schema matching the validation already enforced in `sleep_kit.config`. Document editor use and add tests that every built-in profile and `examples/custom_dataset.yaml` validate against both the schema and runtime loader.

Acceptance: schema adds no runtime dependency and does not weaken existing validation.

## Add structured file details to output validation

**Labels:** `good first issue`, `validation`, `api`

Introduce a typed validation finding with relative file, check name, and message while retaining the current `errors` compatibility view. Update CLI JSON, API docs, corrupt-artifact tests, and migration notes.

Acceptance: multiple corrupt files remain visible, no absolute source paths appear, compatibility behavior is tested.

## Expand synthetic `epoch_table` reader coverage

**Labels:** `good first issue`, `annotations`, `tests`

Add table fixtures for headers, delimiters, ignored columns, blank rows, and invalid labels in `tests/test_annotations.py`. Fix only behavior contradicted by the current reader contract; do not infer semantics from a real dataset.

Acceptance: every case is synthetic, exception messages identify the invalid condition, no data file is committed.
