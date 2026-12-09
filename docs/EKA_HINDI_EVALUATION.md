# Eka Medical ASR Hindi → Kannada Clinical Evaluation

Evaluated locally on 10 December 2026 in WSL (`bhasha-asr` worker + `IndicTrans2-320M` CPU) on **40 clinical conversation clips** (`685.15s` audio, `2.16s–25.02s` per clip) streamed from [`ekacare/eka-medical-asr-evaluation-dataset`](https://huggingface.co/datasets/ekacare/eka-medical-asr-evaluation-dataset) (`config=hi`, `split=test`, `MIT` license). Sanitized aggregate metrics and representative outputs are saved in [`docs/verification/EKA_HINDI_EVAL_2026-12-10.json`](verification/EKA_HINDI_EVAL_2026-12-10.json); audio WAVs remain outside Git under `~/bhasha-asr-audio/eka-hi-med/`.

*(Scope note: these `40` clips are genuine Hindi/English doctor-patient dialogues evaluated cleanly for `hi` ASR and `hi → kn` term preservation. Because Eka supplies verified Hindi+English transcripts without parallel Kannada translations, `hi → kn` `chrF++`/`BLEU` continues to be reported on paired `FLEURS` in [`docs/STAGE4_CASCADE_RESULTS.md`](STAGE4_CASCADE_RESULTS.md). Upstream clips `eka_hi_13` and `eka_hi_15` appeared as duplicates in the public HF stream and were retained identically for reproducibility.)*

## 1. Hindi Clinical ASR (`IndicConformer` CTC)

Evaluated via the warm local `SwappableAsrManager` Unix-socket worker (`indicconformer_stt_hi_hybrid_rnnt_large.nemo`, greedy CTC; `79.476s` total ASR inference across `685.15s` speech) using `src/bhasha_bridge/evaluation/asr.py:error_rates`:

| Subset | Clips / Audio | Canonical WER (`error_rates`) | Canonical CER (`error_rates`) | Diagnostic No-Punct WER / CER |
| --- | --- | ---: | ---: | ---: |
| **Overall (`eka_hi_01`–`40`)** | 40 / `685.15s` | **65.58%** (`1366/2083`) | **58.48%** (`4237/7245`) | 60.51% / 56.53% |
| **Devanagari-script transcripts** | 23 / `393.68s` | **56.87%** (`654/1150`) | **45.65%** (`1749/3831`) | 51.12% / 43.44% |
| **Transcripts with Latin English tokens** | 17 / `291.47s` | **76.31%** (`712/933`) | **72.88%** (`2488/3414`) | 71.48% / 71.44% |

Key ASR observations on spontaneous doctor-patient speech:
- Just as seen in the Kannada code-mixed study, monolingual Hindi `IndicConformer` emits Devanagari transliterations (`वायरल फिवर`, `मेडिसिन`, `एलर्जी`) against Latin tokens (`viral fever`, `medicine`, `allergy`) and suffers severe clinical misrecognitions on drug names and accents (`Augmentin 650 mg` → `डक्यूमेंटिंग सिक्स फिफ्टमग`, `खाँसी` "cough" → `फांसी` "noose", `MRI` → `म्री`, `viral fever` → `विराल फिवर`).
- Rapid doctor-patient turn switching on longer `20s–25s` conversational clips caused intermittent phrase omissions (`eka_hi_03`, `eka_hi_06`, `eka_hi_38`) relative to clean read `FLEURS` speech (`18.18%` WER).

## 2. Hindi → Kannada Translation & Medical-Term Preservation (`R03`, `R04`, `R08`)

Executed with `IndicTrans2-320M` (`trust_model_code=True`, CPU; peak RSS `1,676.77 MiB`) paired with provisional glossary [`medical.v2.json`](../src/bhasha_bridge/glossary/medical.v2.json) (`0.2.0-candidate`) and [`safeguards.py`](../src/bhasha_bridge/safeguards.py) (`2.6.0`). All `40` clips fit within the `256`-token bound (`skipped=0`):

| Track & Mode | Items | Input Rewrites | Output Changes | Medical-Term Preservation (*provisional*) | Warning Items | Mean MT Latency (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Track B: Unconfirmed ASR Cascade (`Baseline` / `Glossary`)** | 40 | 0 | 0 | **11.11%** (`8 / 72`) / **11.11%** (`8 / 72`) | 28 / 28 | — |
| **Track A: Confirmed Transcript — `Baseline`** | 40 | — | — | **29.17%** (`21 / 72`) | 35 | 14.659 |
| **Track A: Confirmed Transcript — `Glossary` (`0.2.0-candidate`)** | 40 | **13** | **11** | **40.28%** (`29 / 72`) | 35 *(fewer per-item warnings)* | **12.590** |

## 3. High-Impact Findings (`R03`, `R04`, `R06`)

1. **Both human confirmation (`R06`) and glossary protection (`R04`) gave large gains on genuine code-mixed Hindi → Kannada dialogues:**
   - Unconfirmed ASR → MT dropped medical-term preservation to **`11.11%`** (`8/72`).
   - Confirming the transcript before MT nearly tripled preservation to **`29.17%`** (`21/72`).
   - Applying `medical.v2.json` deterministic term assistance pushed confirmed preservation up another **`+11.11` percentage points (`29.17%` → `40.28%`, `29/72`)**, cut safeguard mismatch counts (`concept_mismatch` `49→44`, `unit_mg`/`ml`/`tablet` `6→3`, `medication_mismatch` `4→3`), and lowered mean MT latency (`14.659s → 12.590s`) by preventing beam degeneration loops.
2. **Concrete glossary rescues from catastrophic baseline failures:**
   - **`eka_hi_19` (`0/6` → `5/6`):** On *"Benadryl cough syrup... Paracetamol 625 mg tablet... fever..."*, unmodified `IndicTrans2` translated *"Benadryl cough syrup"* as **`ಬೆನಾಡ್ರಿಲ್ ಸಿಹಿತಿಂಡಿ`** (*"Benadryl sweet candy"*) and looped `ಸಿಹಿತಿಂಡಿ` 50+ times until token truncation, losing all 6 terms. Glossary assistance prevented the loop and preserved `after_meals` (`ಊಟದ ನಂತರ`), `morning`, `Paracetamol 625 mg`, `tablet` (`ಮಾತ್ರೆ`), and `fever` (`ಜ್ವರ`).
   - **`eka_hi_04` (`1/3` → `2/3`):** On *"itching, itching होता है? ... Fluconazole"*, unmodified `IndicTrans2` hallucinated **`ಇಟ್ಟಿಗೆಗಳು`** (*"bricks"*) 46 times; Glossary normalized `itching` → `ತುರಿಕೆ`, breaking the repetition loop and retaining `Fluconazole`.
   - **`eka_hi_03` (`2/5` → `3/5`), `eka_hi_20` (`3/6` → `4/6`), `eka_hi_24` (`3/5` → `4/5`):** Glossary recovered `viral` (`ವೈರಸ್`), `cough`, `fever`, `temperature`, and `weight`.
3. **Honest limitations & regressions surfaced:**
   - **`eka_hi_23` (`1/2` → `0/2`):** Baseline output `"ಬಿಪಿ"` matched `blood_pressure`, whereas Glossary's `ರಕ್ತದೊತ್ತಡವಿದೆ` (with Kannada copula `-ವಿದೆ`) missed exact uninflected alias matching and normalized `"pulse"` to `"ವೇಗ"` (*speed*), underscoring why native inflection review and human confirmation remain essential (`R06`).
   - Even when Glossary stopped the repetition loop in `eka_hi_19`, MT introduced a spurious negation (`"ಇಲ್ಲ"`), triggering `safeguards` — demonstrating why **both glossary assistance and confirmation-gated review before TTS work best together**.
