# Custom Consented Kannada Evaluation (`KN_S01`, 100-Sentence Script)

Evaluated locally on 9 December 2026 in WSL using the team's first consented fictional Kannada speaker recording (`speaker_id: KN_S01`, `330.64s` speech across `21` silence-aligned, unclipped `16 kHz` PCM16 WAV chunks) paired against the speaker's verified 100-line script (`Bhasha Bridge – Kannada Recording Script.pdf`, SHA-256 `4b25db54bad128d6fe1cd2064810aaafffbb7f2d314517d6ed6997dac137edf8`).

Raw audio, speaker identifiers, and line-level review artifacts remain outside Git under private WSL storage (`~/bhasha-private/healthcare-kn/`). Sanitized aggregate metrics are stored in [`docs/verification/CUSTOM_KN_EVAL_2026-12-09.json`](verification/CUSTOM_KN_EVAL_2026-12-09.json).

## Dataset Composition & Privacy Boundary

- **Consent & content (`R09`):** Team confirmed explicit speaker consent obtained on 2026-12-09 for 100% fictional ASHA/community clinical scenarios; zero real patient data.
- **Part 1 — Plain Kannada (`lines 1–80`):** 80 single-sentence clinic greetings, symptoms, history checks, dosage schedules, and follow-up turns (`kn_bb_001_clean`–`kn_bb_080_clean`), aligned cleanly across `17` silence-boundary chunks (`277.30s`).
- **Part 2 — Code-Mixed Kannada + English (`lines 81–100`):** 20 sentences mixing Kannada syntax with spoken Latin-script clinical words (`fever`, `vomiting`, `loose motions`, `weakness`, `chest pain`, `skin`, `medicine`, `allergy`, `diabetes`, `high BP`, `blood pressure normal`, `sugar level high`, `hemoglobin low`, `oxygen level low`, `tablet`, `syrup`, `paracetamol`, `ORS`, `pregnant`; `kn_bb_006_cm`–`kn_bb_057_cm`), aligned across `4` silence-boundary chunks (`53.34s`).

## 1. Custom Kannada ASR (`IndicConformer` CTC)

Evaluated with `src/bhasha_bridge/evaluation/asr.py:error_rates` on `indicconformer_stt_kn_hybrid_rnnt_large.nemo` (CPU, greedy CTC; peak process RSS `1,761.07 MiB`; total ASR inference `23.417s` over `330.64s` audio):

| Subset | Chunks / Audio | Canonical WER (`error_rates`) | Canonical CER (`error_rates`) | Diagnostic No-Punctuation WER | Diagnostic No-Punctuation CER |
| --- | --- | ---: | ---: | ---: | ---: |
| **Overall (`lines 1–100`)** | 21 / `330.64s` | **56.39%** (`247/438`) | **26.41%** (`735/2783`) | 45.89% (`201/438`) | 23.64% (`633/2783`) |
| **Part 1 — Clean (`lines 1–80`)** | 17 / `277.30s` | **52.92%** (`181/342`) | **20.63%** (`457/2215`) | 42.40% (`145/342`) | 17.61% (`375/2215`) |
| **Part 2 — Code-Mixed (`lines 81–100`)** | 4 / `53.34s` | **68.75%** (`66/96`) | **48.94%** (`278/568`) | 58.33% (`56/96`) | 47.08% (`258/568`) |

Why code-mixed ASR CER more than doubled (`17.61%` → `47.08%`):
- Monolingual Kannada `IndicConformer` outputs strictly Kannada script (`ಫೀವರ್`, `ವಾಮೆಟಿಂಗ್`, `ಲೂಸ್ ಮೋಶನ್ಸ್`, `ವೀಕ್ನೆಸ್`, `ಟ್ಯಾಬ್ಲೆಟ್`), which misses ASCII/Latin tokens in the reference (`fever`, `vomiting`, `tablet`) and introduces phonetic distortions on critical clinical terms (`chest pain` → `ಚೆಸ್ಪೀನ್`, `hemoglobin` → `ನಗಡ್`, `fever` → `ಫವ`, `loose motion` → `ಉಸ್ ಮೋಶನ್`, `pregnant` → `ಪ್ರೇಗ್ನೆಟ್`).
- Spoken conversational variants in Part 1 (`ನಂಗೆ` vs. `ನನಗೆ`, `ಮೊದ್ಲು` vs. `ಮೊದಲು`, split compound nouns like `ತಲೆ ನೋವಿದೆ` vs. `ತಲೆನೋವು ಇದೆ`) raise word-level edit rates relative to read news/encyclopedic `FLEURS` speech (`12.00%` WER).

## 2. Kannada → Hindi Translation & Medical-Term Preservation (`R03`, `R04`, `R08`)

Executed with `IndicTrans2-320M` (`trust_model_code=True`, CPU, peak RSS `1,369.80 MiB`) paired with provisional glossary [`medical.v2.json`](../src/bhasha_bridge/glossary/medical.v2.json) (`0.2.0-candidate`, `100` concepts) and [`safeguards.py`](../src/bhasha_bridge/safeguards.py) (`2.6.0`).

Two tracks compare **Control (unconfirmed ASR cascade)** vs. **Proposed (on-screen confirmed script + glossary/safeguards)**:

| Evaluation Track & Split | Items | Input Rewrites | Output Changes | Medical-Term Preservation (`Baseline` vs. `Glossary`, *provisional*) | Safeguard Warning Items (`B` / `G`) | Mean MT Latency (s) |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| **Track B: Unconfirmed ASR Cascade (Overall)** | 21 chunks | 0 | 0 | **64.06%** (`41/64`) / **64.06%** (`41/64`) | 18 / 18 chunks | — |
| **Track B: ASR Cascade — Part 1 Clean** | 17 chunks | 0 | 0 | **74.42%** (`32/43`) / **74.42%** (`32/43`) | 15 / 15 chunks | — |
| **Track B: ASR Cascade — Part 2 Code-Mixed** | 4 chunks | 0 | 0 | **42.86%** (`9/21`) / **42.86%** (`9/21`) | 3 / 3 chunks | — |
| **Track A: Confirmed Script (Overall)** | 100 lines | 14 | 6 | **86.67%** (`65/75`) / **85.33%** (`64/75`) | 46 / 47 lines | 1.159 / 1.156 |
| **Track A: Confirmed — Part 1 Clean (`1–80`)** | 80 lines | 0 | 0 | **90.38%** (`47/52`) / **90.38%** (`47/52`) | 37 / 37 lines | 1.143 / 1.143 |
| **Track A: Confirmed — Part 2 Code-Mixed (`81–100`)** | 20 lines | **14** | **6** | **78.26%** (`18/23`) / **73.91%** (`17/23`) | 9 / 10 lines | 1.223 / 1.209 |

Note on Track A / Track B expected concept denominators: chunk-level `expected_concepts` deduplicates repeated concepts across adjacent sentences within a chunk (`64` chunk-unique concepts vs. `75` line-level concepts across individual lines).

## 3. Honest Research Findings & Error Analysis (`R03`, `R04`, `R06`)

1. **Confirmation gate recovers nearly half of lost code-mixed medical concepts (`R06`):** Moving from unconfirmed ASR output (`Track B Part 2`: `42.86%`, `9/21`) to on-screen confirmed text (`Track A Part 2`: `78.26%` baseline / `73.91%` glossary) nearly doubled medical-term preservation because corrupted speech forms (`ಫವ` → Hindi `"फफूंद"`, fungus; `ಚಸ್ಪೀನ್` → untranslated `"चस्पिन"`) were corrected before MT.
2. **Why `glossary.assist` made zero rewrites on raw ASR (`0/21`):** `IndicConformer` emits Kannada script tokens (`ಫೀವರ್`, `ಬಿಪಿ`, `ಟ್ಯಾಬ್ಲೆಟ್`), whereas `glossary.assist` matches Latin English code-mixed aliases (`fever`, `BP`, `tablet`). On confirmed Part 2 script lines (`Track A Part 2`), glossary assistance activated cleanly on **`14 / 20` (`70%`)** code-mixed prompts and altered **`6`** Hindi outputs.
3. **Where Glossary (`medical.v2.json`) helped vs. hurt on Part 2 (null/tradeoff evidence):**
   - **Clear clinical improvement (`[093] blood_sugar`):** `"ನಿಮ್ಮ sugar level high ಇದೆ."` Baseline produced literal non-medical Hindi `"आपका चीनी स्तर उच्च है।"` (*sugar/sweetness level*, `0/1`); Glossary normalized `"sugar"` → `"ರಕ್ತದ ಸಕ್ಕರೆ"` so MT produced `"आपका रक्त शर्करा स्तर उच्च है।"` (`1/1`). Similarly on `[091]`, `"BP"` improved from `"बी. पी."` to `"रक्तचाप"`.
   - **Taxonomy mismatch (`[090] blood_pressure` vs. `hypertension`):** Baseline rendered `"उच्च बी. पी."` (`2/2`); Glossary yielded clinically cleaner `"उच्च रक्तचाप"`, which matched concept `hypertension` rather than `blood_pressure` (`1/2`), depressing the automatic `blood_pressure` preservation count despite valid Hindi meaning.
   - **Inflection shift (`[084] weakness`):** Replacing `"weakness"` with noun `"ದೌರ್ಬಲ್ಯ"` led MT to shift `"कमजोरी हो रही है"` (`1/1`) to adjective `"कमजोर हो रहा हूँ"` (`0/1`), bypassing noun-only `कमजोरी` matching.
   - **Over-broad alias (`[097] cough_syrup`):** Mapping generic `"syrup"` under `cough_syrup` expanded `"ರಾತ್ರಿ ಈ syrup ಅನ್ನು ಎರಡು ಚಮಚ ಕುಡಿಯಿರಿ."` into `"खाँसी सिरप"` (*cough syrup*), adding an unstated clinical specification (`medication_mismatch` triggered).
   - **Alias / spelling gaps surfaced:** Baseline `"ओ. आर. एस."` (spaced vs. unspaced `ओआरएस`, caught by `exact_term_changed`), `"हेमोग्लोबिन"` (vs. `हीमोग्लोबिन`), `"लोस मोशन"` (transliteration error), and `"ತುರಿಕೆ"` → `"जलन"` (*burning* instead of *itching*, caught by `concept_mismatch`) highlight concrete lexicon & warning improvements for future work.

## 4. Remaining Validation Gaps

- **No verified native Hindi translations (`R08`, `R10`):** Hindi outputs were exported privately for offline team review (`custom_review_100.csv`); therefore reference-based Hindi `chrF++` / `BLEU` on these 100 clinical prompts remain pending.
- **No Hindi speaker recordings:** `hi → kn` ASR/cascade clinical scoring remains general-domain only (`FLEURS`: `18.18%` WER, `30.57` `chrF++`).
- **Provisional glossary (`R04`):** All `100` concepts in `medical.v2.json` stay `provisional` until clinical/native sign-off.
