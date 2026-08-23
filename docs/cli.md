# CLI reference

The canonical command is `sleepkit-psg`. Run `sleepkit-psg <command> --help` for the installed version's complete argument list.

## Exit codes and streams

| Code | Meaning |
|---:|---|
| `0` | The command and every selected record or artifact succeeded. |
| `1` | The command completed, but required pairing, a record, or an artifact failed. |
| `2` | Arguments, configuration, paths, or I/O setup prevented the command from running. |

Machine-readable results go to standard output. Progress and errors go to standard error. This separation permits `sleepkit-psg ... > result.json` without losing diagnostics.

## `demo`

```bash
sleepkit-psg demo --output <empty-directory>
```

Runs one deterministic synthetic record through the installed preprocessing and validation code. It requires no profile file, repository checkout, or network connection.

## `profiles` and `show-profile`

```bash
sleepkit-psg profiles [--json]
sleepkit-psg show-profile <name-or-yaml-path>
```

`profiles` lists built-in profile names and evidence status. `show-profile` loads and validates a built-in or custom YAML profile before printing its normalized contract.

## `scan`

```bash
sleepkit-psg scan \
  --profile <name-or-yaml-path> \
  --input-root <signal-root> \
  [--annotation-root <annotation-root>] \
  [--details] \
  [--write-manifest <path>] \
  [--require-complete-pairing]
```

`scan` applies profile globs and named `record_id` regular expressions without reading signal samples. `--details` includes every unmatched relative path. `--require-complete-pairing` changes an incomplete scan from exit `0` to exit `1`.

## `preprocess`

Required arguments are `--profile`, `--input-root`, and `--output-root`. A separate `--annotation-root` is optional.

Common controls:

| Argument | Behavior |
|---|---|
| `--channels C4 E1` | Select canonical profile channels in this exact output order. |
| `--target-sfreq 100` | Override the positive target rate in hertz. |
| `--normalization none` | Choose `none`, `recording_zscore`, or `epoch_zscore`. |
| `--sequence-length 20` | Set the positive number of epochs per sequence. |
| `--workers 4` | Use record-level worker processes. |
| `--limit 10` | Select the first ten records after deterministic ID sorting. |
| `--overwrite` | Reprocess completed records only under the same processing contract. |
| `--output-format npz` | Choose `npz`, `legacy`, or `both`. |
| `--require-complete-pairing` | Reject any unmatched signal or annotation. |

`--fail-fast` requires one worker. Without it, record-level failures are isolated and reported together.

### Logging

`--log-level` accepts `DEBUG`, `INFO`, `WARNING`, or `ERROR`. `--log-file` appends package progress to a file outside `--output-root` while retaining standard-error logging.

Each `main()` call installs its own `sleep_kit` handlers, then removes and closes only those handlers. The prior package logger state is restored, and the host application's root logger is not reconfigured. This matters for notebooks, test runners, embedded use, and immediate file deletion on Windows.

### Identifier pseudonymization

```bash
sleepkit-psg preprocess \
  --profile /path/to/profile.yaml \
  --input-root /path/to/signals \
  --output-root outputs/private \
  --hash-ids \
  --id-salt-file /secure/path/id-salt.bin
```

The salt must be non-empty and is never copied. Provenance contains only its SHA-256 fingerprint. Pseudonymization is not anonymization.

## `validate`

```bash
sleepkit-psg validate --output-root <run>
```

Validation reports every corrupt record or sequence artifact it can inspect. A valid report does not establish montage correctness, scoring quality, dataset completeness, or suitability for diagnosis.
