#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${ROOT_DIR}/env"
PYTHON_BIN="${VENV_DIR}/bin/python"
PIP_BIN="${VENV_DIR}/bin/pip"

# Default CSV paths (override with MERCHANT_CSV / SPORTS_CSV env vars if you want)
MERCHANT_CSV="${MERCHANT_CSV:-${ROOT_DIR}/data/merchant_feed.csv}"
SPORTS_CSV="${SPORTS_CSV:-${ROOT_DIR}/data/sports_fairings_master.csv}"
OUTPUT_DIR="${OUTPUT_DIR:-${ROOT_DIR}/output}"

# Create venv if it doesn't exist
if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
fi

# Install Python dependencies
"${PIP_BIN}" install -r "${ROOT_DIR}/requirements.txt" >/dev/null

# Ensure output dir exists
mkdir -p "${OUTPUT_DIR}"

# Run the pipeline (fully dynamic brand/model/year extraction)
"${PYTHON_BIN}" "${ROOT_DIR}/fairings_pipeline.py" \
  --merchant "${MERCHANT_CSV}" \
  --sports "${SPORTS_CSV}" \
  --output-dir "${OUTPUT_DIR}" \
  "$@"
