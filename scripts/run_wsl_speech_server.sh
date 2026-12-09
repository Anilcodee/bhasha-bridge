#!/usr/bin/env bash
# Explicit local speech/text development launch. No installation or downloads.
set -euo pipefail
cd "$(dirname "$0")/.."
export BHASHA_MODEL_DIR="${BHASHA_MODEL_DIR:-$HOME/bhasha-models/indictrans2-320m-ffb7582}"
export BHASHA_TRUST_MODEL_CODE=1 BHASHA_MODEL_DEVICE=cpu
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
KN_CHECKPOINT="${BHASHA_KN_ASR_CHECKPOINT:-$HOME/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo}"
HI_CHECKPOINT="${BHASHA_HI_ASR_CHECKPOINT:-$HOME/bhasha-asr-models/hi-deada84/indicconformer_stt_hi_hybrid_rnnt_large.nemo}"
EXTRA_ARGS=()
if [ -f "$HI_CHECKPOINT" ]; then
  EXTRA_ARGS+=(--hi-checkpoint "$HI_CHECKPOINT")
fi
TTS_BASE="${BHASHA_TTS_DIR:-$HOME/bhasha-tts-models}"
if [ -d "$TTS_BASE/hi" ] || [ -d "$TTS_BASE/kn" ]; then
  export BHASHA_TTS_DIR="$TTS_BASE"
fi
exec "$HOME/.venvs/bhasha-model/bin/python" -m bhasha_bridge.launch_speech \
  --asr-python "$HOME/.venvs/bhasha-asr/bin/python" \
  --kn-checkpoint "$KN_CHECKPOINT" \
  "${EXTRA_ARGS[@]}" \
  --socket "$HOME/.local/run/bhasha/asr.sock" --port 5055
