# Stage 4: Bidirectional speech, TTS, and cascade evaluation

Executed locally on 9 December 2026 across all approved model components (`R01`–`R08`, `R10`) using isolated WSL Python 3.12 environments (`bhasha-model` and `bhasha-asr`) after user approval of model setup and checkpoint downloads.

**The complete bidirectional Hindi ↔ Kannada speech-to-speech cascade (`IndicConformer` CTC ASR → editable transcript confirmation → `IndicTrans2` MT + provisional glossary/warnings → user translation review → confirmation-gated `MMS-TTS` VITS playback) now executes locally on CPU with real models.**

## Environments and acquired checkpoints

- **MT (`IndicTrans2`):** `ai4bharat/indictrans2-indic-indic-dist-320M` (`ffb7582b6d43791f1fb26b2153fc065f2e9ea575`, MIT, 1,296,939,939 bytes, SHA-256 verified) in `/home/anilk/bhasha-models/indictrans2-320m-ffb7582`.
- **Kannada ASR (`IndicConformer`):** `ai4bharat/indicconformer_stt_kn_hybrid_ctc_rnnt_large` (`c42a17ebe0c461cb230664c2e46c42f381973a5b`, MIT, 523,192,320 bytes, SHA-256 `c3c461b6382097c72164b64e9af4b126f7932d9ff35b0cf9523fc4eb2873c852`) in `/home/anilk/bhasha-asr-models/kn-c42a17e`.
- **Hindi ASR (`IndicConformer`):** `ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large` (`deada84ce880997c56ee933aa21571d768264700`, MIT, 523,192,320 bytes, SHA-256 `7cad1308751a56aed1fda1f30c9078077b1906a2e04454f92128d327561d9008`) in `/home/anilk/bhasha-asr-models/hi-deada84`.
- **Open TTS fallback (`MMS-TTS` VITS):** `facebook/mms-tts-hin` (`1d83b223ec78e30b944f7d96bd117eb3d7023303`, CC-BY-NC-4.0) and `facebook/mms-tts-kan` (`30e3c5d533e8c559c10bf0d25637fea51b95bd7c`, CC-BY-NC-4.0) in `/home/anilk/bhasha-tts-models/{hi,kn}`.
- `SwappableAsrManager` (`src/bhasha_bridge/asr_worker.py`) and `LocalVitsSynthesizer` (`src/bhasha_bridge/providers/tts.py`) keep at most one ASR and one TTS model active per worker/process to fit within 6.4 GiB WSL RAM.

## Measured standalone Hindi ASR (`FLEURS hi_in`)

Three licensed Google `FLEURS` Hindi development clips (`CC BY 4.0`, [raw report](verification/ASR_HINDI_ATTEMPT1_2026-12-09.json), [summary](verification/ASR_HINDI_SUMMARY_2026-12-09.md)):

| Clip | Audio (s) | Load (s) | Inference (s) | WER | CER |
| --- | ---: | ---: | ---: | ---: | ---: |
| `fleurs-hi-dev-1573` | 22.68 | 51.241 | 2.298 | 5.71% | 1.57% |
| `fleurs-hi-dev-1532` | 14.64 | 0.000 | 1.278 | 27.59% | 12.39% |
| `fleurs-hi-dev-1609` | 9.48 | 0.000 | 0.855 | 25.00% | 23.81% |

- **Micro WER:** `18.18%` (16 / 88 reference words); **Micro CER:** `11.11%` (36 / 324 code points). Note: clips `1532` and `1609` use Arabic digits (`56`, `108`, `41`, `11`, `2`, `70`) in publisher references while `IndicConformer` emits spoken Hindi number words (`छप्पन`, `एक सौ आठ`, etc.), inflating digit-unnormalized edit rates.
- **Mean inference:** `1.477 s`; **Peak Linux RSS:** `1,650.54 MiB`.

## Measured bidirectional paired cascade (`FLEURS` parallel references)

Executed via `scripts/evaluate_cascade.py` over the persistent swappable ASR worker + `IndicTrans2` + `medical.v2.json` (`0.2.0-candidate`) + `LocalVitsSynthesizer` against aligned Google `FLEURS` `CC BY 4.0` dev translations (`3/3` parallel reference coverage in each direction; [kn→hi report](verification/CASCADE_KN_HI_2026-12-09.json), [hi→kn report](verification/CASCADE_HI_KN_2026-12-09.json)):

| Direction | Clips | ASR WER / CER | `chrF++` (Baseline / Glossary) | `BLEU` (Baseline / Glossary) | Mean model wall (s, B / G) | Medical terms matched |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| `kn → hi` | 3 | 12.00% / 1.59% | 40.84 / 40.84 | 17.39 / 17.39 | 36.93 / 31.51 | 0 (general-domain clips) |
| `hi → kn` | 3 | 18.18% / 11.11% | 30.57 / 30.57 | 0.0001 / 0.0001 | 28.19 / 25.60 | 0 (general-domain clips) |

Note on metrics:
- On agglutinative Kannada (`hi → kn`), exact whitespace 4-gram `BLEU` drops near zero despite reasonable character/subword overlap (`chrF++ = 30.57`).
- Because `FLEURS` clips are general-domain (not clinical), `term_total = 0` and clinical `medical_term_preservation_rate` remains `None` / pending consented healthcare audio.
- Model wall times exclude human transcript verification and translation review time; first-arm runs include one-time model loading.

## Verified integration & unit test coverage

- **Windows lightweight suite (`.venv`, Python 3.14.2):** `108` discovered — **106 passed, 2 Linux-only skipped** (`UnixLifecycleTests`).
- **WSL `bhasha-model` & `bhasha-asr` suites:** **108 / 108 passed** (0 skipped).
- **Frontend Node recorder & state suite (`node --test tests/test_speech_frontend.cjs`):** **10 / 10 passed**.
- **Real-model integration suites in WSL:**
  - `test_real_tts.py`: **1/1 passed** (`15.11s`, real Hindi + Kannada VITS WAV synthesis).
  - `test_real_indictrans2.py`: **4/4 passed** (`42.23s`, bidirectional CLI/Flask/`0.2.0-candidate` glossary/`2.6.0` safeguards).
  - `test_real_asr.py`: **2/2 passed for `kn`** and **2/2 passed for `hi`** (`67.19s`).
  - `test_real_speech_pipeline.py` against live `run_wsl_speech_server.sh`: **3/3 passed** (`136.74s`), exercising `kn → hi` and `hi → kn` speech transcription, confirmation, review, `409` rejection of unreviewed synthesis, `200 audio/wav` RIFF synthesis, and `/health` reporting `stage: "speech_cascade"` and `inference_ready: true`.

## Launch the full application locally

From PowerShell in the repository root (free WSL RAM if other heavy apps are running):

```powershell
wsl -d Ubuntu --exec bash /mnt/c/Users/anilk/Downloads/bhasha_bridge/scripts/run_wsl_speech_server.sh
```

Then open `http://127.0.0.1:5055/`.

## Remaining non-engineering / research gaps

- **Clinical & public medical audio benchmarks (`R08`–`R10`):** Consented Kannada speaker evaluation (`100` fictional lines: `80` plain + `20` code-mixed) is documented in [`docs/CUSTOM_KANNADA_EVALUATION.md`](CUSTOM_KANNADA_EVALUATION.md), and 40 `Eka Medical ASR` Hindi clinical dialogue clips are benchmarked `hi → kn` in [`docs/EKA_HINDI_EVALUATION.md`](EKA_HINDI_EVALUATION.md); custom team-recorded Hindi participant clips remain pending.
- **Clinical & native human validation (`R04`, `R08`):** Verified native Hindi target translations for the 100 custom Kannada lines (`BLEU`/`chrF++`), clinical sign-off on the 100 provisional glossary terms in `src/bhasha_bridge/glossary/medical.v2.json`, and the `40` paired rows in `docs/review/stage25/translation_review.csv` remain pending review.
- **Live speaker hardware microphone acceptance:** Interactive live microphone `hi → kn` turns and pre-recorded `kn → hi` WAV uploads succeeded on local hardware (`2026-12-10`); formal multi-speaker clinic room testing remains future work.
