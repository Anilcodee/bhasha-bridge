# Text comparison diagnostic

`scripts/evaluate_stage2.py` compares both modes using one pretrained provider on `data/evaluation/stage2.v1.json` (40 synthetic sentences). Raw actual outputs and automatic proxies are in `docs/verification/STAGE2_PAIRED_2026-11-22.json`; methodology/failure analysis is in `docs/STAGE2_RESULTS.md`. No clinical accuracy or warning precision is established. chrF++ has no verified reference data.

The later speech/cascade WER/CER/MT evaluation remains future work. No real patient data is used.
