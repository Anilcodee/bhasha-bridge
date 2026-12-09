#!/usr/bin/env bash
# Explicit local speech/text development launch. No installation or downloads.
set -euo pipefail
cd "$(dirname "$0")/.."
export BHASHA_MODEL_DIR="${BHASHA_MODEL_DIR:-$HOME/bhasha-models/indictrans2-320m-ffb7582}"
export BHASHA_TRUST_MODEL_CODE=1 BHASHA_MODEL_DEVICE=cpu
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
exec "$HOME/.venvs/bhasha-model/bin/python" -m bhasha_bridge.launch_speech \
  --asr-python "$HOME/.venvs/bhasha-asr/bin/python" \
  --checkpoint "$HOME/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo" \
  --socket "$HOME/.local/run/bhasha/asr.sock" --port 5055
