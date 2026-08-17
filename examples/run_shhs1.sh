#!/usr/bin/env bash
set -euo pipefail

psgprep scan \
  --profile shhs1 \
  --input-root "${SHHS1_EDF_ROOT:?set SHHS1_EDF_ROOT}" \
  --annotation-root "${SHHS1_ANNOTATION_ROOT:?set SHHS1_ANNOTATION_ROOT}"

psgprep preprocess \
  --profile shhs1 \
  --input-root "${SHHS1_EDF_ROOT}" \
  --annotation-root "${SHHS1_ANNOTATION_ROOT}" \
  --output-root "${PSGPREP_OUTPUT_ROOT:-outputs/shhs1}" \
  --workers "${PSGPREP_WORKERS:-4}"
