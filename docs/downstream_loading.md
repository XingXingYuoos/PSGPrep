# Load output for a downstream model

First create a small validated output without network access:

```bash
sleepkit-psg demo --output sleepkit-demo
python examples/load_sequences.py sleepkit-demo --batch-size 1
```

The loader reports:

```json
{
  "batches": 1,
  "sequences": 1,
  "x_dtype": "float32",
  "x_per_sequence": [
    20,
    2,
    3000
  ],
  "y_dtype": "int8",
  "y_per_sequence": [
    20
  ]
}
```

Import the bounded iterator in a training program:

```python
from examples.load_sequences import iter_sequence_batches

for x, y in iter_sequence_batches("outputs/shhs1", batch_size=32):
    logits = model(x)  # adapt x only at the framework boundary
    update_metrics(logits, y)
```

Each `x` batch is `float32 [batch, epoch, channel, sample]`; `y` is `int8 [batch, epoch]`. The example reads one record NPZ at a time and never enables pickle loading. It deliberately does not depend on PyTorch, TensorFlow, or JAX.

Before training:

1. Run `sleepkit-psg validate` on the complete output.
2. Read `channels`, `sfreq`, and `epoch_seconds` from each archive instead of assuming them.
3. Split by `subject_id` from record metadata. Never split by epoch or sequence.
4. Keep visits from one participant in the same partition.
5. Record `run_contract_sha256` and `profile_digest_sha256` with model results.
6. Decide explicitly whether stage `5` (`UNKNOWN`) is excluded, masked, or modeled.

The iterator checks structural shape and dtype. It does not certify label quality, channel polarity, participant grouping, or leakage-free study design.
