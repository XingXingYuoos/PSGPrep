# Migration from PSG_data_prepare

## Command mapping

| Previous pattern | PSGPrep replacement |
|---|---|
| Edit `dir_path` inside a Python script | Pass `--input-root`, `--annotation-root`, and `--output-root` |
| Sort PSG and label lists, then `zip` | Named regex pairing in a YAML profile |
| Dataset-specific `label2id` dictionary | `annotation.stage_map` plus a canonical mapper |
| `raw.pick_channels(signal_name)` | Ordered channel candidates with reference provenance |
| Whole-record `StandardScaler` | `--normalization recording_zscore` |
| Reshape to 20 epochs | `processing.sequence_length` or `--sequence-length` |
| One NPY per sequence | Default compressed record/sequence NPZ |
| Bare `except` / printed failure | `errors.jsonl`, nonzero exit, and `--fail-fast` |
| Manual rerun | Completion markers and resumable processing |

## Compatibility command

For the closest output behavior to the previous two-channel scripts:

```bash
psgprep preprocess \
  --profile <profile> \
  --input-root <signals> \
  --annotation-root <annotations> \
  --output-root <destination> \
  --normalization recording_zscore \
  --sequence-length 20 \
  --output-format both
```

The result is intentionally not bit-for-bit identical. PSGPrep uses polyphase resampling, explicit bounded alignment, stable file IDs, atomic writes, and no implicit random subject cap. Compare representative arrays before changing an established experiment.

## Behavioral differences requiring attention

- The old code sometimes filled six canonical channel slots with zeros and selected two later. PSGPrep resolves only requested output channels and fails if required channels are missing.
- Fuzzy substring matching could select the wrong electrode. PSGPrep uses exact or normalized exact matching by default.
- The old code could infer a unit from signal standard deviation. PSGPrep uses the reader's declared unit contract.
- The old code silently discarded many length mismatches and recordings with too few stages. PSGPrep reports the exact reason.
- The default is no normalization. This prevents model-specific preprocessing from becoming an undocumented shared-data property.
- Random subject limiting is replaced by deterministic sorted `--limit`; study sampling should be designed and recorded outside the preprocessing layer.
