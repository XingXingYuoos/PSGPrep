# Dataset profiles and verification

Profiles encode software behavior, not dataset access rights. No profile should be treated as evidence that a dataset is downloaded, that every record has the same channels, or that an old release matches a new release.

## Status vocabulary

| Status | Meaning |
|---|---|
| `core-tested` | The exact profile contract and reader path have a repository synthetic end-to-end test. |
| `bounded-smoke-tested` | The local snapshot was fully paired by filename and one deterministic real record passed preprocessing plus artifact validation. It is not a full-recording audit. |
| `locally-verified` | A named local release additionally passed pairing, header, annotation, alignment, and output checks. |
| `migrated-unverified` | Rules were migrated from legacy code and require release-specific real-data validation. |

The packaged dataset profiles initially use `migrated-unverified` unless the complete validation chain is documented. This avoids turning a historical alias table into an unsupported scientific claim.

## Built-in inventory

| Profile | Signal | Annotation | Migrated origin |
|---|---|---|---|
| `abc` | EDF | NSRR Profusion XML | local `cfgData` / channel table |
| `ccshs` | EDF | NSRR Profusion XML | local configuration |
| `cfs` | EDF | NSRR Profusion XML | local configuration |
| `dcsm` | EDF | duration-coded `hypnogram.ids` | local reader |
| `dod` | HDF5 | HDF5 `hypnogram` | local converter |
| `hmc` | EDF | event text | public repo + local reader |
| `homepap` | EDF | NSRR Profusion XML | local configuration |
| `isruc` | EDF/REC | one label per line | public repo + local aliases |
| `mass13` | EDF | event CSV text | local reader |
| `mesa` | EDF | NSRR Profusion XML | local configuration |
| `mnc` | EDF | EANNOT | local MNC readers |
| `mros1`, `mros2` | EDF | NSRR Profusion XML | local configuration |
| `nchsdb` | EDF | event TSV | local reader |
| `physionet2018` | MATLAB | HDF5 timeline | public repo + local reader |
| `shhs1`, `shhs2` | EDF | NSRR Profusion XML | public repo + local configuration |
| `sleep_edf_cassette` | EDF | EDF annotations | public repo |
| `sleep_edf_telemetry` | EDF | EDF annotations | public repo |
| `sof` | EDF | NSRR Profusion XML | local configuration |
| `stages` | EDF | clock-time CSV | local offset reader |
| `wsc` | EDF | epoch table | local reader |

## Required real-data validation

For each dataset release:

1. Record the dataset name, release/version, visit, source, and access date.
2. Run `sleepkit-psg scan --details`; investigate every unmatched and duplicate record.
3. Read every EDF header or a documented bounded subset. Inventory raw channel labels, sample rates, physical units, duration, and measurement start time.
4. Verify that each selected source channel has the montage claimed by the profile. Confirm whether it is already referenced before subtracting a reference.
5. Compare raw annotation labels against `stage_map`; do not infer numeric semantics from another dataset.
6. Check stage epoch duration, annotation offset, midnight handling, lights markers, and signal/label length differences.
7. Run a bounded preprocessing sample and inspect `errors.jsonl`, channel QC, label counts, and output waveforms.
8. Run the full dataset only after the bounded sample passes. Report failure counts rather than deleting exceptions.
9. Split downstream data by `subject_id`, keeping visits together.

To promote a profile to `locally-verified`, document the exact release and checks in a pull request. Do not change the status based only on successful YAML parsing or one file.

Sleep-EDF profiles explicitly use annotation-bounded truncation because some recordings contain signal before or after the scored hypnogram; the subsequent Wake rule retains at most 30 minutes around scored sleep.

## Custom profiles

Start from `examples/custom_dataset.yaml`. Pairing regexes must contain a named `record_id` group on both sides. `subject_regex` must contain `subject_id`. Candidate channel matching is ordered and exact after alphanumeric normalization; substring matching is intentionally unavailable.

If a channel may be either raw or pre-referenced, list bipolar labels in `pre_referenced`, raw labels in `sources`, candidate references in `references`, and set `reference_required: true`. The output manifest reports `select_pre_referenced`, `select_as_recorded`, or `subtract_reference` for every channel.

ISRUC files commonly use a `.rec` suffix while containing EDF data. On platforms supported by symbolic links, SleepKit PSG creates a short-lived `.edf` alias in the operating-system temporary directory; it never modifies or copies the source recording.
