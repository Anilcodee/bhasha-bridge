# Stage 1 real IndicTrans2 baseline results

Completed on 2026-11-22 for R01-R03, with text timing diagnostics supporting R08. The user explicitly approved acquisition of this checkpoint and authorized Flask text-provider integration. The actual pretrained checkpoint executed successfully in both directions; **Stage 1 is complete**. ASR, TTS, microphone recording, glossary protection and the later controlled research evaluation remain unimplemented.

## Provenance and environment

- Model: `ai4bharat/indictrans2-indic-indic-dist-320M`.
- Pinned revision: `ffb7582b6d43791f1fb26b2153fc065f2e9ea575`.
- Model license: MIT, verified from the downloaded LICENSE. Custom source retains its existing notices and was inspected before execution; weights and model code were not edited.
- Downloaded snapshot: 1,296,939,939 bytes across 14 top-level files; duplicate `.bin` weights excluded.
- Source/revision/file hashes: [snapshot manifest](verification/INDICTRANS2_SNAPSHOT_2026-11-22.json). Safetensors SHA-256 matched the pinned Hugging Face file metadata. Model files remain in `/home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582`, outside Git.
- Ubuntu 26.04.1 under WSL2; AMD Ryzen 7 5700U, 16 logical CPUs; WSL has about 7.4 GiB total RAM and 2 GiB swap. The diagnostic used four PyTorch CPU threads and one interop thread.
- Managed Python 3.12.16; torch 2.6.0+cpu; transformers 4.51.3; IndicTransToolkit 1.1.1; numpy 2.2.6; sentencepiece 0.2.1. [Full installed versions](../requirements/model-cpu-py312.lock.txt). Windows Python 3.14.7 and Ubuntu system Python 3.14.4 were retained.
- No dependency upgrade/downgrade or checkpoint compatibility patch was required. The existing adapter worked with the pinned runtime. Its model information now reads the local acquisition manifest; it does not rehash 1.28 GB of weights on every request.
- Inference was offline/local-only, CPU FP32, eager attention, five beams, one returned sequence, no sampling, 256 source-token limit and 256-new-token generation cap. Standard IndicProcessor preprocessing/postprocessing is retained; no healthcare glossary was added.
- `hi` maps to `hin_Deva`; `kn` maps to `kan_Knda`.

## Measured performance

- First model load in the 14-probe process: **13.53 s**. Subsequent calls reported zero reload time.
- Complete probe loop wall time, including initial model loading: **44.15 s**.
- Peak resident memory: **1276.55 MiB (1.25 GiB)**, measured with Linux `getrusage(RUSAGE_SELF).ru_maxrss`.
- RSS is the high-water mark of the diagnostic process, including imported libraries, model and inference allocations. It is not total Windows/WSL RAM, GPU memory, a reserved-memory requirement or a guarantee for larger inputs/concurrent workers.
- Translation timing includes processor creation, preprocessing, tokenization, generation, decoding and postprocessing; excludes lazy model load and browser/HTTP/user-review time. It is not full speech-turn latency. PyTorch import/thread setup occurs before the timed probe loop.

| Direction | Probes | Minimum (s) | Median (s) | Mean (s) | Maximum (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hindi -> Kannada | 7 | 1.530 | 2.265 | 2.196 | 2.822 |
| Kannada -> Hindi | 7 | 1.247 | 2.215 | 2.155 | 3.437 |

All 14 probes produced nonempty outputs without runtime errors. These are sequential short-input diagnostic timings from this machine, not a benchmark acceptance threshold. The real CLI integration separately measured 12.30 s load and 1.58 s inference. The Windows browser session measured 12.50 s initial load / 1.73 s translation, then 2.08 s in the opposite direction with no model reload; variation includes OS cache and scheduling effects.

## Actual input and generated output

The following table is rendered directly from [the raw process results](verification/INDICTRANS2_PROBES_2026-11-22.json). Outputs are uncorrected model text, not manually supplied translations. Inputs are fictional author-written probes with no verified target references. Kannada input wording and clinical judgments still require native review.

| Probe | Source input | Actual generated translation | Inference (s) |
| --- | --- | --- | ---: |
| `hi_everyday` | आज मौसम अच्छा है। | ಇಂದು ಹವಾಮಾನವು ಚೆನ್ನಾಗಿದೆ. | 1.736 |
| `hi_symptom` | मुझे दो दिन से बुखार है। | ನನಗೆ ಎರಡು ದಿನಗಳಿಂದ ಜ್ವರವಿದೆ. | 1.926 |
| `hi_code_mixed` | मेरा BP high है और मुझे headache है। | ನನಗೆ ಹೆಚ್ಚಿನ ಬಿಪಿ ಇದೆ ಮತ್ತು ತಲೆನೋವು ಇದೆ. | 2.373 |
| `hi_medicine` | मैं paracetamol 500 mg लेता हूँ। | ನಾನು ಪ್ಯಾರಸಿಟಮಾಲ್ ಅನ್ನು 500 ಮಿ. ಗ್ರಾ. ತೆಗೆದುಕೊಳ್ಳುತ್ತೇನೆ. | 2.822 |
| `hi_dosage` | खाने के बाद 1 गोली दिन में 2 बार लें। | ಊಟದ ನಂತರ ದಿನಕ್ಕೆ 2 ಬಾರಿ 1 ಮಾತ್ರೆ ತೆಗೆದುಕೊಳ್ಳಿ. | 2.724 |
| `hi_negation` | मुझे बुखार नहीं है। | ನನಗೆ ಜ್ವರವಿಲ್ಲ. | 1.530 |
| `hi_number_negation` | दर्द 3 दिन से है, 5 दिन से नहीं। | ನೋವು 3 ದಿನಗಳದ್ದಾಗಿದೆ, 5 ದಿನಗಳದ್ದಲ್ಲ. | 2.265 |
| `kn_everyday` | ಇಂದು ಹವಾಮಾನ ಚೆನ್ನಾಗಿದೆ. | आज मौसम अच्छा है। | 1.334 |
| `kn_symptom` | ನನಗೆ ಎರಡು ದಿನಗಳಿಂದ ಜ್ವರ ಇದೆ. | मुझे दो दिनों से बुखार है। | 2.012 |
| `kn_code_mixed` | ನನ್ನ BP high ಇದೆ ಮತ್ತು ನನಗೆ headache ಇದೆ. | मेरा बी. पी. उच्च है और मेरा सिरदर्द है। | 3.437 |
| `kn_medicine` | ನಾನು paracetamol 500 mg ತೆಗೆದುಕೊಳ್ಳುತ್ತೇನೆ. | मैं पैरासेटामोल 500 मिलीग्राम लेता हूँ। | 2.346 |
| `kn_dosage` | ಊಟದ ನಂತರ 1 ಮಾತ್ರೆಯನ್ನು ದಿನಕ್ಕೆ 2 ಬಾರಿ ತೆಗೆದುಕೊಳ್ಳಿ. | भोजन के बाद 1 गोली दिन में 2 बार लें। | 2.495 |
| `kn_negation` | ನನಗೆ ಜ್ವರ ಇಲ್ಲ. | मुझे बुखार नहीं है। | 1.247 |
| `kn_number_negation` | ನೋವು 3 ದಿನಗಳಿಂದ ಇದೆ, 5 ದಿನಗಳಿಂದ ಅಲ್ಲ. | दर्द 3 दिनों से है, 5 दिनों से नहीं। | 2.215 |

## Observations and limitations

- Everyday and fever/duration probes produced target-script outputs in both directions. The two-day duration appears retained. These observations are not independent human verification.
- In the English-term probes, `BP` is transliterated as Kannada `ಬಿಪಿ` or Hindi `बी. पी.`, and `headache` is translated rather than copied literally. The Kannada-to-Hindi output `मेरा बी. पी. उच्च है और मेरा सिरदर्द है।` is awkward Hindi; its clinical meaning and phrasing need review. Latin-token identity is not guaranteed by this baseline.
- `paracetamol` is rendered in the listener script (`ಪ್ಯಾರಸಿಟಮಾಲ್` / `पैरासेटामोल`); `500` remains present. `mg` is rendered as `ಮಿ. ಗ್ರಾ.` / `मिलीग्राम`. A native reviewer must confirm drug spelling/identity and unit interpretation; no verified glossary or clinical entity scoring is available.
- Both dosage outputs appear to retain after-food timing, one tablet and twice-daily frequency. Hindi-to-Kannada reorders digits from `[1, 2]` to `[2, 1]`, so the raw strict `digit_surface_match` flag is false. This flag measures digit-string order only: reordering is not evidence of a numerical/dosage error, and a true flag is not proof that the numbers attach to the right entities.
- The simple fever negations remain negative (`ಜ್ವರವಿಲ್ಲ` / `बुखार नहीं है`). The 3-day/not-5-day probes retain both digits and an explicit negative phrase. No obvious negation flip was observed in these specific probes; this does not establish safe handling of unseen or more complex negation.
- No original reference translations were used, so BLEU/chrF++ or a medical-term preservation percentage would be unjustified. There was no approved clinical reviewer and no clinical accuracy claim is made. This is not a replacement for the later controlled baseline/glossary comparison.
- Long inputs, dialects, audio, accents and real patient speech were not evaluated. Source text beyond 256 model tokens is rejected, and generation is capped; paragraph completeness is not guaranteed. Only one process/short sequential CPU requests were performance tested.
- The optional integration run emitted upstream SWIG deprecation warnings while all checks passed. No model loading or inference error occurred. No dependency compatibility workaround was necessary.

## Flask and browser verification

- One lazily constructed provider is stored per app in `app.extensions["translator"]`. It loads weights on the first valid request and reuses them under a lock. Default startup without configuration preserves the inactive scaffold and imports no AI runtime.
- `POST /api/translate` accepts JSON `{source, target, text}` for `hi->kn` or `kn->hi`, and returns actual `translation` plus separate `load_seconds` / `inference_seconds` fields under `timing`. Request size is capped at 16 KiB and text at 2000 characters, with the additional model token limit enforced by the adapter.
- Explicit failures: 400 invalid input/token limit; 413 oversized request; 415 non-JSON; 503 unavailable model/runtime; 502 inference failure. Error bodies omit utterances, credentials and internal exception text. There are no placeholder translations or retained utterance logs.
- `/health` distinguishes `configured`, `ready`, `error` and `unconfigured` MT. `translation_ready` becomes true only after successful translation. `inference_ready` remains false because the speech cascade does not exist. An errored provider can recover on a later valid request.
- The original page layout, colours and source/target fields are retained. A text-only Translate button is enabled when the provider is configured. Record, confirmation and playback remain disabled. Editing input/direction clears prior output and prevents stale in-flight results from being shown.
- Windows browser verification used the Codex in-app browser, which reached the WSL server via `http://127.0.0.1:5055/`. Hindi input `मुझे बुखार नहीं है।` generated `ನನಗೆ ಜ್ವರವಿಲ್ಲ.`; Kannada input `ನನಗೆ ಜ್ವರ ಇಲ್ಲ.` generated `मुझे बुखार नहीं है।`. The second request did not reload the model. Standalone Chrome was minimized and was not used for the completed UI check.
- [Windows HTTP and observed UI evidence](verification/FLASK_HTTP_2026-11-22.json). The local development server was left running for review at task completion; it is not a deployment.

![Verified text translation UI](verification/TRANSLATION_UI_2026-11-22.jpg)

## Tests and reproducible commands

- **37 model-free tests passed in Windows and WSL**, including all 27 earlier tests, explicit provider doubles, both language directions, Unicode/input/error paths, configured startup without AI/network access, health states and permanently inactive speech controls.
- **Three opt-in real-model integration tests passed** in 27.416 s: actual CLI output and separate metadata, actual Flask calls in both directions with reuse, and direct provider calls in both directions.
- Python compilation, Windows/WSL `pip check`, JavaScript syntax and documentation links/whitespace checks passed. Remote GitHub Actions was not run. Default CI installs only lightweight Flask dependencies and never downloads weights.
- [Current run/setup commands](WSL_SETUP.md) include existing-environment server, CLI, probe and integration invocations. Do not recreate or download the already installed environment/snapshot to repeat a local test.

## Files created or updated for this completion

- Added approved pinned-download script and checksum manifest; fictional probe JSON, real probe runner and raw results; WSL server launch helper; HTTP/browser evidence and this report.
- Added `tests/test_translation_api.py` and extended the opt-in real integration test. Updated Flask factory/routes/health, template, CSS and new `static/translation.js`, plus JS package data and line-ending attributes.
- The translation adapter gained manifest-backed source metadata only; model weights, custom checkpoint code and its translation algorithm were not changed. Updated README/spec/architecture/plan/workflow/setup status and direct requirements comments.
- No commits, reset, public publishing, system Python changes, Windows AI dependencies, new repository copy, ASR, TTS, healthcare glossary, RAG, FHIR or autonomous agents were introduced.

## Remaining work

Stage 1 needs no further implementation for its stated acceptance gate. Native-speaker/clinical review, broader controlled evaluation and deployment decisions remain future work. Stop here until the user requests another stage; do not automatically begin ASR, TTS or glossary implementation.
