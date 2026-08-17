## Summary

Describe the software change and its evidence boundary.

## Scientific contract

- Dataset release/visit:
- Raw labels and canonical mapping changed:
- Channel/montage/reference behavior changed:
- Alignment/filter/normalization/exclusion behavior changed:
- Participant grouping changed:

## Validation

- [ ] `python scripts/release_check.py`
- [ ] `python -m build`
- [ ] Synthetic regression test added or updated
- [ ] Real-data scope and count units documented when applicable
- [ ] No PSG, annotations, clinical data, IDs, credentials, salts, or local absolute paths included
