# Bhasha Bridge

Hindi <-> Kannada interpretation research for ASHA workers and community members, including English clinical code-mixing.

**Stage 4 / TTS / Metrics engineering scaffolding is now implemented (model-free tested; real Hindi ASR & TTS weight acquisition/execution pending user approval).** The codebase now includes bidirectional (`hi <-> kn`) ASR worker/UI routing with memory-bounded single-active-language model swapping, an optional local VITS TTS adapter (`LocalVitsSynthesizer`) strictly gated behind explicit user translation review (`POST /api/speech/<turn_id>/synthesize`), a 100-concept provisional glossary (`medical.v2.json`, preserving frozen `medical.v1.json`), and pure-Python `BLEU`, `chrF++`, R10 utterance validation, and paired cascade evaluation (`evaluate_cascade.py`). Real model execution on this host requires WSL environment setup, checkpoint approval, and freeing WSL memory; custom consented recordings and clinical/bilingual review remain pending.

**Stage 3B ran Kannada WAV → ASR → editable transcript confirmation → Hindi translation → glossary safeguards → output review inside Flask.** [Working features, actual outputs, timings, memory and commands](docs/STAGE3B_RESULTS.md).

**Stage 3A Kannada CPU CTC feasibility succeeded on 2026-12-08.** Three real FLEURS clips produced 12.0% WER and 1.59% CER; see [actual outputs, timings, memory, compatibility and commands](docs/ASR_RESULTS.md). This is a small general-domain diagnostic, with no clinical accuracy claim. All 71 model-free tests, two real ASR tests and four existing real translation integrations passed.

**Stage 2 glossary experiment and Stage 2.5 review readiness are implemented; clinical validation remains pending.** Human-review cases remain unreviewed.

**Stage 1 is complete: real IndicTrans2 text translation runs locally in WSL.** Both text directions and baseline/glossary modes remain available independently of speech. Stage 3B adds Kannada speech input and transcript/Hindi review; TTS, Hindi speech input, placeholder protection and clinical validation remain unimplemented.

## Open the local application

Open [Bhasha Bridge](http://127.0.0.1:5055/) while the WSL development server is running. If it has stopped, run this in PowerShell:

```powershell
wsl -d Ubuntu --exec bash /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/run_wsl_speech_server.sh
```

Do not start a second server on the same port. The helper uses both existing isolated Linux environments and checkpoints offline; it downloads/installs nothing. It binds Flask to localhost with reload/debug disabled and connects to ASR through an owner-private Unix socket. Ctrl+C stops the launcher's owned children; a pre-existing reused worker is left alive. Models load on first valid use and remain available for repeated requests. The original text layout is retained with a separate Kannada speech section.

Text-only fallback: use `scripts/run_wsl_text_server.sh` in the same command. This still works without ASR and leaves the speech section unconfigured. See [lifecycle and exact commands](docs/STAGE3B_RESULTS.md).

## Evidence and setup

- [Actual outputs, timings, peak RAM and limitations](docs/BASELINE_RESULTS.md).
- [Integrated Kannada speech-to-Hindi results and setup](docs/STAGE3B_RESULTS.md).
- [18-scenario draft recording kit for 9 December](docs/recording_kit/README.md); all healthcare audio/references/consent remain pending.
- [Current WSL setup and exact rerun commands](docs/WSL_SETUP.md).
- [Model/license/access and inference notes](docs/TRANSLATION_BASELINE.md).
- [Full installed Linux dependency versions](requirements/model-cpu-py312.lock.txt).
- [Scope specification](docs/PROJECT_SPEC.md), [repository instructions](AGENTS.md), [architecture](docs/ARCHITECTURE.md), [implementation plan](docs/IMPLEMENTATION_PLAN.md), and [workflow](docs/WORKFLOW.md).

The historical Stage 1 probe loaded the model in 13.53 s, translated short inputs in 1.25-3.44 s each and reached 1276.55 MiB peak process RSS. Current integrated timings are in the Stage 3B report. These are machine-specific smoke diagnostics, not clinical quality or production latency guarantees. Review medical terms, numbers, dosage relations and negation before use.

## CLI example

Run in PowerShell using the existing Linux venv/snapshot:

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-model/bin/python -m bhasha_bridge.translate --model-dir /home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582 --trust-model-code --source hi --target kn --text 'मुझे दो दिन से बुखार है।'
```

Use `--source kn --target hi` for Kannada input; `--text-file` supports UTF-8 files. Actual translation is printed on stdout, with model provenance/settings and separate load/inference timings on stderr. No fake or pass-through translator is used.

## HTTP contract

`POST /api/translate` with JSON `{"source":"hi","target":"kn","text":"..."}` returns `translation` and `timing`. It permits only the two approved directions. Limits: 16 KiB request, 2000 characters and 256 model source tokens. Errors use explicit JSON codes/statuses; unconfigured inference returns 503.

`GET /health` reports MT and ASR configuration/readiness. `translation_ready` is true after a successful translation; `speech_text_ready` additionally requires loaded ASR. Full `inference_ready` stays false because TTS/the complete cascade is unavailable. Default startup without providers preserves the inactive scaffold. Startup/CI/tests never fetch checkpoints. The new confirmed speech routes and lifecycle are documented in [Stage 3B](docs/STAGE3B_RESULTS.md).

## Model-free checks

From the repository root in PowerShell, the preserved Windows environment still runs without AI packages:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q src tests scripts
.\.venv\Scripts\python.exe -m pip check
node --test tests/test_speech_frontend.cjs
git diff --check
```

Current checks: 93 Python tests in each environment (Windows: 91 passed/2 Linux-only skips; both WSL environments: all 93 passed), seven model-free Node recorder tests and eight opt-in real integrations (2 ASR, 4 MT, 2 live speech). Models/cache/credentials stay in Linux outside Git; both system Pythons/environments remain unchanged. [Exact invocations and limitations](docs/STAGE3B_RESULTS.md). No next stage starts automatically.

## Stage 2: provisional glossary and consistency experiment

Implemented a 50-concept candidate glossary, configurable baseline/glossary modes, heuristic warnings and a local review indicator. The existing checkpoint is reused. **80 real translations** were run on 40 synthetic sentences (20 per direction). Automatic term-alias recall moved from 60.7% to 64.3%; clinical improvement remains unproven. Placeholder probes failed and public placeholder protection remains disabled.

See [design/schema/API and exact commands](docs/STAGE2_DESIGN.md) and [full comparative results, raw outputs and failures](docs/STAGE2_RESULTS.md). All candidate terms/references remain unreviewed; no qualified validation or chrF++/warning precision claim is made. The existing `POST /api/translate` accepts optional `mode` (default `baseline`) and adds structured warnings. Choose the mode in the existing page; its text-only review checkbox remains a local indicator. Stage 3B separately adds speech-turn review; TTS remains unavailable.

## Stage 2.5 review readiness

[Review CSV](docs/review/stage25/translation_review.csv): 40 paired cases with both real outputs, expected information, original/current warnings and blank per-mode reviewer fields. All cases are unreviewed. [Reviewer guide](docs/REVIEW_GUIDE.md) and [error analysis / reproducible summary](docs/STAGE25_ANALYSIS.md) document the 10 changed-output cases, vomiting failure and warning gaps. Checker 2.5.0 adds marker/count warnings and fixes observed negation/number-word boundary coverage without changing model output. Stage 2 scores remain historical, not recalculated clinical accuracy. These review artifacts remain unchanged by ASR work.

## Historical Stage 3A standalone Kannada ASR execution

[Actual execution and PowerShell commands](docs/ASR_RESULTS.md); [historical feasibility/model comparison](docs/ASR_FEASIBILITY.md). The user accepted Kannada access and approved acquisition. The pinned 523.2 MB checkpoint was downloaded once, SHA-256 verified, then reused without retransferring weights. The separate Linux Python 3.12 ASR environment now loads the official NeMo fork and runs real CPU CTC inference. PyArrow 16.1.0 resolves the observed NumPy ABI mismatch.

All three Stage 3A Kannada outputs and publisher references are in [the generated summary](docs/verification/ASR_KANNADA_SUMMARY_2026-12-08.md). That standalone run measured 22.88 s load, 0.86–2.22 s inference and 1,682.36 MiB peak process RSS. Its development clips do not evaluate healthcare, code-mixing, short-turn suitability or held-out accuracy. Stage 3A did not integrate speech into Flask; the subsequent explicitly authorized Stage 3B does, while retaining the separate environments and original evidence.

## Current Stage 3B workflow and recording preparation

Record with actual speaker consent or upload a licensed integer PCM WAV; preview it, then transcribe. Audio/preview is released after the processing attempt, so explicitly save an agreed research recording **before Transcribe**. Review/correct Kannada and click its confirmation button to obtain Hindi. Review/correct Hindi separately; edits/mode changes invalidate the previous confirmation. Existing glossary modes/warnings are preserved. No automatic speech playback occurs.

[All actual Stage 3B outputs and measurements](docs/verification/STAGE3B_LIVE_SUMMARY_2026-12-08.md): three warm HTTP turns took 9.22–24.85 s excluding human review, with sampled Flask+ASR RSS peaking at 3,006.89 MiB. [The full report](docs/STAGE3B_RESULTS.md) distinguishes cold/offline/persistent/live runs and their limitations. General-domain WER/CER remain 12.00%/1.59%; no clinical accuracy is established.

[18-scenario draft Kannada recording kit](docs/recording_kit/README.md) is ready for the possible 9 December session. It includes prompts/reference drafts, instructions, blank consent and a pending manifest. Actual agreement, recordings and native/critical-fact review are still pending. Store real participant audio/consent outside this OneDrive checkout and other synchronized folders; use the kit's private WSL location. No healthcare recordings or results were fabricated.
