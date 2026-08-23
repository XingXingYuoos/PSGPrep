# Draft article: SleepKit PSG 2.1.1

Status: unpublished draft. Replace the release and CI placeholders only after publication succeeds.

SleepKit PSG 2.1.1 focuses on a small but consequential reliability gap: repeated CLI calls now leave the host logging configuration as they found it, and log files are closed before `main()` returns. A Windows regression test removes the log file and its directory immediately after preprocessing.

The release also adds an installed, offline check:

```bash
python -m pip install sleep-kit-psg
sleepkit-psg demo --output sleepkit-demo
```

The demo creates a deterministic EEG/EOG record, processes 20 epochs into one sequence, validates the artifacts, and returns nonzero if either step fails. It ships in the wheel and does not require a repository checkout or network connection.

Documentation now starts with that runnable path, then moves detailed API, CLI, profile, output, validation, and migration material into task pages. A public Sleep-EDF tutorial records an actual one-record run: one pair, 841 epochs, 42 sequences, and valid NPZ output. That evidence remains deliberately narrow. Eighteen packaged profiles have one-record historical smoke evidence; four remain migrated and unverified. None is presented as a full-dataset certification.

The release workflow is prepared for PyPI Trusted Publishing. A tag runs the declared Python matrix on Ubuntu and Windows, builds wheel and sdist once, audits them, and passes the same files to GitHub Release and PyPI. The workflow cannot publish until the maintainer configures the protected `pypi` environment and matching PyPI Trusted Publisher.

Release URL: TODO after publication

PyPI URL: TODO after publication

Known boundary: TODO copy from the final validation report
