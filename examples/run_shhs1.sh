#!/usr/bin/env bash
set -euo pipefail

sleepkit-psg scan \
  --profile shhs1 \
  --input-root "${SHHS1_EDF_ROOT:?set SHHS1_EDF_ROOT}" \
  --annotation-root "${SHHS1_ANNOTATION_ROOT:?set SHHS1_ANNOTATION_ROOT}"

sleepkit-psg preprocess \
  --profile shhs1 \
  --input-root "${SHHS1_EDF_ROOT}" \
  --annotation-root "${SHHS1_ANNOTATION_ROOT}" \
  --output-root "${SLEEPKIT_OUTPUT_ROOT:-outputs/shhs1}" \
  --workers "${SLEEPKIT_WORKERS:-4}"
