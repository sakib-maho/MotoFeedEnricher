#!/usr/bin/env bash
set -euo pipefail

# Project root
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${ROOT_DIR}/env"
PYTHON_BIN="${VENV_DIR}/bin/python"
PIP_BIN="${VENV_DIR}/bin/pip"

# Create venv if needed
if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
fi

# Install deps quietly
"${PIP_BIN}" install -r "${ROOT_DIR}/requirements.txt" >/dev/null

# Run tests
echo "Running tests with ${PYTHON_BIN} ..."
"${PYTHON_BIN}" "${ROOT_DIR}/tests/test.py" "$@"
