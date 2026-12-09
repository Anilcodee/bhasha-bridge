#!/usr/bin/env bash
# Local development only. Reuses the approved Linux snapshot; never downloads weights.
set -euo pipefail
cd "$(dirname "$0")/.."

export BHASHA_MODEL_DIR="${BHASHA_MODEL_DIR:-$HOME/bhasha-models/indictrans2-320m-ffb7582}"
export BHASHA_TRUST_MODEL_CODE=1
export BHASHA_MODEL_DEVICE=cpu
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4

exec "$HOME/.venvs/bhasha-model/bin/python" -m flask \
  --app bhasha_bridge:create_app run --host 127.0.0.1 --port 5055 --no-reload
