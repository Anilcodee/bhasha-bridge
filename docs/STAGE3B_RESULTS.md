# Stage 3B: Kannada speech to reviewable Hindi text

Executed locally on 8 December 2026 for R01/R02/R05/R06/R07/R08 and the fictional-data boundaries R09/R10. The user explicitly authorized browser recording, persistent ASR and Flask integration for this milestone. No additional models, checkpoint transfers, package installation, system Python change, Hindi ASR or TTS was performed.

**The local WAV → Kannada ASR → transcript confirmation → Hindi translation → glossary warnings → output review demonstration works with real models.** The microphone implementation and its lifecycle/PCM encoding are tested with explicit device doubles. An actual consenting-speaker microphone session and healthcare evaluation remain pending for 9 December or later; a speaker's availability is not consent. This is a research prototype, not a clinically validated interpretation system.

## What now works

- Existing Hindi↔Kannada text translation and baseline/glossary modes remain available independently of ASR.
- A separate, owner-private Linux ASR worker retains one lazy Kannada IndicConformer CPU CTC instance. Flask/IndicTrans2 stay in the existing translation environment; NeMo stays in ASR. Only the existing local checkpoints are used.
- Browser WAV upload, permission attestation, audio preview/pause and discard were exercised on real licensed FLEURS audio. The recorder requests microphone permission after a deliberate click, captures mono PCM using Web Audio/AudioWorklet, stops at 30 seconds, supports preview/discard and has an optional explicit WAV download. No automatic recording retention.
- Recognition returns **only Kannada text**, with no automatic MT call. Users can correct it, select a mode and explicitly confirm before translation. Hindi can then be corrected and separately marked reviewed. Generated text, human edits and original ASR text remain distinct. Input/mode edits invalidate confirmation and stale output/review; the backend enforces revisions and states.
- Matched provisional terminology and structured warnings come from the unchanged `TranslationPipeline`. Warning absence and a user's review click do not establish clinical accuracy.
- Health distinguishes unconfigured, configured/lazy, loaded, busy and unavailable ASR states. `speech_text_ready` is separate from `inference_ready`, which stays false because the complete interpretation/TTS system is unavailable.

## Actual execution and measurements

Three genuine Google FLEURS Kannada development WAVs were reused from the already licensed/downloaded Stage 3A fixtures. [Publisher provenance, original/prepared hashes and references](verification/ASR_FLEURS_MANIFEST_2026-12-08.json); attribution/license is Google FLEURS, CC BY 4.0, [dataset card](https://huggingface.co/datasets/google/fleurs). No corpus/checkpoint was downloaded again. All Hindi strings below and in the linked evidence are actual IndicTrans2 output; they are not expert-verified reference translations.

1. **Phase A, sequential isolated offline probe:** the ASR subprocess exited before MT loaded. A genuine 11.70-second WAV produced Kannada and Hindi; total processing wall time was **64.062 s** (ASR load 39.439 s, ASR inference 1.309 s, PCM preparation 0.338 s, MT load 13.013 s, MT inference 7.029 s, plus process overhead). [Raw offline evidence](verification/STAGE3B_OFFLINE_2026-12-08.json). This explicitly unreviewed research command is separate from the interactive confirmation API and does not claim human review.
2. **Phase B, persistent worker + evaluator:** six technical turns over three distinct clips, both modes, one unchanged worker instance. First ASR load **38.474 s**, first MT load **12.750 s**, cold turn **64.531 s**. Subsequent ASR/MT load times were zero. Warm turn wall times were **6.617–14.720 s**. Sampled combined ASR+evaluator RSS peaked at **3,016.55 MiB**; at least **4,987.50 MiB** remained available in WSL. [Raw](verification/STAGE3B_PERSISTENT_2026-12-08.json), [generated full outputs/timings](verification/STAGE3B_PERSISTENT_SUMMARY_2026-12-08.md).
3. **Phase E, actual live Flask HTTP pipeline:** three warm technical turns with explicit programmatic confirmation requests and the actual running Flask/ASR processes:

| Clip | Audio s | PCM preparation s | ASR inference s | MT inference s | HTTP audio→Hindi wall s |
| --- | ---: | ---: | ---: | ---: | ---: |
| fleurs-kn-dev-1512 | 23.58 | 1.083 | 4.127 | 12.588 | 17.832 |
| fleurs-kn-dev-1601 | 12.78 | 0.593 | 2.140 | 6.441 | 9.222 |
| fleurs-kn-dev-1519 | 11.70 | 0.556 | 2.000 | 22.274 | 24.854 |

All ASR/MT load times in this warm live run were zero. Peak sampled **Flask + ASR RSS was 3,006.89 MiB**, with minimum WSL available memory **5,026.50 MiB** out of **7,607.87 MiB**. Sampling ran every 100 ms and summed simultaneous `/proc/<pid>/statm` RSS; shared pages are counted twice, launcher/client excluded. WSL MemAvailable includes other processes and reclaimable memory. These are sampled peaks, not continuous measurements or Windows host RAM totals. [Raw live report](verification/STAGE3B_LIVE_HTTP_2026-12-08.json), [all actual transcripts/translations](verification/STAGE3B_LIVE_SUMMARY_2026-12-08.md).

**ASR micro WER remained 12.00% (6/50 words); CER 1.59% (7/439 code points)** across these three distinct clips. Repeated modes are not extra independent recordings. Normalization is unchanged: NFC + casefold + whitespace collapse, punctuation/digits/combining marks retained; CER excludes whitespace and counts code points. References are exact publisher transcripts, not independently adjudicated native/clinical references.

The measurements exclude human thinking, transcript correction and translation review. Programmatic confirmation in evaluation exercises the software boundary; it is not a human judgment. Single-run CPU timings varied significantly, including a 22.274-second warm MT request. Do not substitute Stage 3A's 22.88-second load or 1.36-second ASR mean for these later integrated measurements, or promise a fixed response time. These 11.7–23.6-second read-speech clips do not validate the preferred 5–10-second healthcare turn pattern, dialects, noise, clinical meaning or generalization outside the development samples. Training-set overlap has not been excluded.

### Example actually produced from audio

Actual ASR, `fleurs-kn-dev-1519`:

```text
 ಅನೇಕ ಸಂದರ್ಭಗಳಲ್ಲಿ ವಿದೇಶದಲ್ಲಿ ಒಂದು ವರ್ಷ ಗ್ಯಾಪ್ ಕೋರ್ಸ್ಗೆ ಸೇರ್ಪಡೆಗೊಳ್ಳುವುದರಿಂದ ನಿಮ್ಮ ತಾಯ್ನಾಡಿನಲ್ಲಿ ಉನ್ನತ ಶಿಕ್ಷಣಕ್ಕೆ ಮರಳುವ ಅವಕಾಶಗಳನ್ನು ಹೆಚ್ಚಿಸಬಹುದು
```

Actual Hindi output:

```text
कई मामलों में विदेश में एक साल के गैप पाठ्यक्रम में दाखिला लेने से आपके गृह देश में उच्च शिक्षा में लौटने के अवसर बढ़ सकते हैं।
```

Baseline and glossary mode used the same ASR text on the FLEURS probes. No matched medical terms were observed for this example; an empty warning list does not certify correctness. Original/confirmed Kannada and Hindi output plus complete warning structures are preserved in the reports. No qualified reviewer judgments have been invented.

## Runtime and lifecycle

The Flask process retains the same optional IndicTrans2 provider and glossary pipeline. It talks to NeMo through bounded JSON/binary HTTP over an **AF_UNIX socket**, not a publicly reachable ASR TCP port. Default socket: `/home/aaditya24004/.local/run/bhasha/asr.sock`; directory 0700, socket 0600. Worker requests run serially. A shared Flask inference lock serializes both ASR and MT calls, including the existing text route, to limit CPU oversubscription. Both environments retain four OMP/MKL threads.

`asr_worker.py` is explicitly started by the launcher; app import/create_app never starts a process, contacts a worker, loads AI libraries or downloads weights. The worker itself loads only on a valid non-silent WAV. The client has a 120-second inference timeout and 0.5-second health timeout. A timed-out/disconnected HTTP caller cannot cancel a running NeMo call; it can finish and clean up, and the worker may temporarily be busy. Do not launch another worker blindly after a timeout. Errors return sanitized 400/413/415/422/409/502/503 responses as appropriate; no pass-through transcript or translation is substituted.

The launcher checks that port 5055 is free, waits for a private worker to start, stops on an owned-worker failure, and shuts down **only children it created**. A pre-existing compatible worker is reused and deliberately left alive when that launcher exits. Duplicate active workers refuse the same socket; a stale owned socket can be reclaimed, while an unrelated file is never replaced. SIGINT/SIGTERM request graceful shutdown; owned children get a bounded grace period before termination escalation. Forced process/OS termination is not a guarantee of Python finally-block cleanup.

Audio stays in browser/HTTP/worker memory except the private temporary WAV required by the existing NeMo file interface. Normal processing/failure paths remove that temporary directory. The app has no audio archive or automatic save. Input audio/preview/download URLs are released after a processing attempt as well as on discard/page exit; microphone tracks/context are released on stop, discard, failure and late permission/worklet completion. Save an agreed research WAV explicitly **before Transcribe** if retention is authorized. Turn text/output stays in a bounded in-memory store: 16 turns, 10-minute access lifetime, purged on the next store operation after expiry; deletion/discard and process exit remove it. No patient/session database or utterance logging was added.

Speech turns are scoped to an ephemeral signed browser-session cookie, use explicit revisions, reject cross-origin speech mutations, return no-store responses and accept only localhost hosts. These controls support a single-laptop research prototype; they do not establish production security or clinical suitability.

## Launch and use from Windows

The existing model environments and checkpoints are ready. From PowerShell in this repository:

```powershell
wsl -d Ubuntu --exec bash /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/run_wsl_speech_server.sh
```

Inside WSL, the equivalent command is:

```bash
cd /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge
bash scripts/run_wsl_speech_server.sh
```

Open [Bhasha Bridge](http://127.0.0.1:5055/). Keep the launcher terminal open. Do not start a second server on that port; stop an older text-only server with Ctrl+C in its terminal first. The full launcher ordinarily owns both new children; Ctrl+C stops both. If it announces reuse of a pre-existing worker, that worker survives. To explicitly stop that local worker after stopping the web server:

```powershell
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model/bin/python -c "from bhasha_bridge.asr_client import AsrWorkerClient; AsrWorkerClient('/home/aaditya24004/.local/run/bhasha/asr.sock').shutdown()"
```

Text-only fallback remains unchanged:

```powershell
wsl -d Ubuntu --exec bash /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/run_wsl_text_server.sh
```

For a reproducible upload, existing prepared FLEURS WAVs were copied to ignored `data/raw/stage3b-fleurs/`. Choose `8405789206067583686-pcm16.wav` for the example above. Select **Appropriately licensed public recording**, attest permission/no patient information, upload, preview, and click **Transcribe**. Check/edit Kannada, choose baseline or glossary, click **Confirm Kannada transcript and translate**, then inspect/correct Hindi and warnings. A review click is a local user judgment, not a verified clinical reference. Any edit/mode change requires review again. Playback controls preview the **input WAV only**; there is no Hindi TTS.

For microphone use, obtain actual speaker consent first, select the fictional-consented basis, check permission, click Record, and respond to the browser permission request yourself. Stop/preview/discard or transcribe. Captured audio is mono PCM16 WAV at the browser's actual sample rate; the existing ASR preprocessing converts supported inputs to 16 kHz. Uploaded files must be uncompressed integer PCM WAV (8/16/24/32-bit, mono/stereo, 8–96 kHz), non-silent, ≤30 seconds and ≤20 MiB. WebM/MP3/float WAV are rejected rather than decoded through a new dependency. Microphone APIs require a suitable secure context/permission; localhost is the intended development origin. [getUserMedia documentation](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia), [AudioWorklet documentation](https://developer.mozilla.org/en-US/docs/Web/API/AudioWorklet). Unsupported/denied microphone access leaves WAV upload available. Live speaker/device acceptance remains pending.

## Recording kit and pending healthcare evaluation

[18-scenario kit](recording_kit/README.md), [Kannada draft prompt cards](recording_kit/PROMPTS.md), [blank consent form](recording_kit/CONSENT_TEMPLATE.md), [pending dataset manifest](../data/recording_kit/kannada_healthcare.v1.pending.json). It covers symptoms, medicine names, negation, quantities/units, allergy and English code-switching. **Zero healthcare audio files exist and no speaker consent/reference verification is claimed.** Draft text/critical facts must be checked before recording, and references must later reflect actual speech, not merely the reading prompt. The evaluation validator rejects pending/non-reference manifests.

The speaker may participate on **9 December 2026** if they agree. Obtain consent, record natural short takes, explicitly save agreed research WAVs privately, verify transcripts against the audio and obtain independent critical-fact/bilingual annotations before healthcare scoring. Critical-term, numeric and negation retention remain **null/pending**, as do clinical accuracy and existing Stage 2.5 expert reviews. The absence of this audio did not block the engineering work.

This checkout is under OneDrive. Git ignore does not stop cloud synchronization: real participant recordings/completed consent must use the private WSL storage described in the kit, outside this checkout/synchronized folders. Only already public licensed FLEURS fixtures were copied to the ignored local browser-test directory.

## Repeat checks and measurements

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q src tests scripts
.\.venv\Scripts\python.exe -m pip check
node --test tests/test_speech_frontend.cjs
```

Real live integration, while the full application is running (only local files/HTTP; no downloads):

```powershell
wsl -d Ubuntu --exec bash -lc 'cd /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge && env BHASHA_RUN_SPEECH_INTEGRATION=1 BHASHA_ASR_WAV=/home/aaditya24004/bhasha-asr-audio/fleurs-kn-dev/8405789206067583686-pcm16.wav /home/aaditya24004/.venvs/bhasha-model/bin/python -m unittest discover -s tests/integration -p test_real_speech_pipeline.py -v'
```

Reproduce the persistent evaluator (fresh output path; this intentionally creates a separate MT evaluator process, so stop the web server first to avoid duplicate MT memory):

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-model/bin/python /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/evaluate_speech_pipeline.py --socket /home/aaditya24004/.local/run/bhasha/asr.sock --model-dir /home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582 --manifest /home/aaditya24004/bhasha-asr-audio/fleurs-kn-dev/manifest.json --output /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tmp/stage3b-repeat.json
```

This command requires a running worker. If the launcher owned and stopped it, start one explicitly in a separate terminal:

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-asr/bin/python -m bhasha_bridge.asr_worker --socket /home/aaditya24004/.local/run/bhasha/asr.sock --checkpoint /home/aaditya24004/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo
```

For actual Flask memory sampling, `scripts/evaluate_live_speech.py --manifest <actual-manifest> --web-pid <current-Flask-PID> --output <fresh-file>` runs against localhost:5055. Obtain the current PID with `wsl -d Ubuntu --exec ps -eo pid,args`; do not reuse an old report's PID. The script verifies that PID belongs to the Bhasha Flask process before sampling. Pure evidence replay:

```powershell
.\.venv\Scripts\python.exe scripts/summarize_speech.py --report docs/verification/STAGE3B_LIVE_HTTP_2026-12-08.json --output tmp/stage3b-summary-repeat.md
```

Use the existing [Stage 3A real ASR commands](ASR_RESULTS.md) and [Stage 1/2 translation commands](WSL_SETUP.md) for standalone tests. Run one heavyweight test process at a time, with the web/worker stopped where they would duplicate loaded models. Existing evaluation JSON/CSV/checkpoints are retained; choose new output paths for every rerun. Remote CI is configured for model-free Python/Node checks but has not been run here.

## Final verification

| Check | Actual result |
| --- | --- |
| Windows lightweight Python suite | 93 discovered: 91 passed, 2 Linux-only lifecycle checks skipped |
| WSL ASR Python suite | All 93 passed |
| WSL translation Python suite | All 93 passed |
| Built-in Node recorder suite | All 7 passed |
| Original real ASR integration suite | Both 2 passed |
| Original real IndicTrans2 integration suite | All 4 passed |
| New real live speech/Flask suite | Both 2 passed |
| Launcher ownership/lifecycle experiment | Owned and reused worker cases passed, no model loaded |
| Compilation and pip consistency | Passed in Windows and both existing WSL environments |
| Preserved research artifacts | Stage 2 dataset/results/glossary, Stage 2.5 review CSV and Stage 3A result hashes unchanged |

The live browser check uploaded an actual licensed WAV, toggled its input preview, displayed actual Kannada, withheld MT until a confirmation action, displayed baseline and glossary Hindi, and invalidated review after Hindi edits and output after a mode change. These are technical test actions, not expert judgments. The final app was relaunched after serial heavyweight tests and the browser refreshed to the latest interface. Startup health returned 200 with ASR/MT configured but lazy/unloaded, TTS unconfigured and full `inference_ready: false`, rather than claiming successful inference merely from configuration.

Software findings fixed and regression-tested: the initial speech error wrapper had intercepted the framework's 413 exception; it now preserves the correct size-limit response. Unix-socket creation initially yielded owner-only 0700; explicit chmod now sets 0600. A discard during delayed worklet loading now immediately releases an already-acquired microphone. The measurement helper's local-name shadowing was corrected before its successful recorded live run. No failed probe was replaced with invented output. Normal ASR temp directories were absent after the real suites completed. Full NeMo compatibility warnings remain those documented in Stage 3A; no vendor/model/dependency patch was added here.

## Files created or modified

- Runtime: `src/bhasha_bridge/__init__.py`, `audio.py`, `providers/indicconformer.py`, `evaluation/asr.py`; new `asr_client.py`, `asr_worker.py`, `speech.py`, `speech_api.py`, `launch_speech.py`.
- UI: `templates/index.html`, `static/styles.css`; new `static/speech.js`, `static/pcm-capture.js`. Existing `translation.js` is unchanged.
- Execution/evidence helpers: new `scripts/run_wsl_speech_server.sh`, `run_offline_speech.py`, `evaluate_speech_pipeline.py`, `evaluate_live_speech.py`, `summarize_speech.py`, `verify_speech_lifecycle.py`.
- Tests: updated `tests/test_asr.py`; new `test_speech.py`, `test_asr_worker.py`, `test_speech_api.py`, `test_speech_frontend.cjs`, `integration/test_real_speech_pipeline.py`. All previous tests are retained.
- Workflow: `.github/workflows/ci.yml` adds model-free built-in Node tests and script compilation. Package/model requirement files and both environments are unchanged.
- Recording kit: `data/recording_kit/kannada_healthcare.v1.pending.json`, `docs/recording_kit/README.md`, `PROMPTS.md`, `CONSENT_TEMPLATE.md`.
- Documentation: `README.md`, `docs/PROJECT_SPEC.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `WORKFLOW.md`, this new report.
- New dated evidence under `docs/verification/`: `STAGE3B_OFFLINE_2026-12-08.json`, `STAGE3B_PERSISTENT_2026-12-08.json`, `STAGE3B_PERSISTENT_SUMMARY_2026-12-08.md`, `STAGE3B_LIVE_HTTP_2026-12-08.json`, `STAGE3B_LIVE_SUMMARY_2026-12-08.md`, `STAGE3B_LIFECYCLE_2026-12-08.json`, `STAGE3B_VERIFICATION_2026-12-08.json`.

Remaining acceptance work: actual live microphone/speaker session, voluntary consent and verified healthcare recordings/references, independent critical-fact/translation review, broader/noisy/dialect/short-turn evaluation and latency distributions. Hindi ASR/TTS and the full two-way speech cascade are deliberately unimplemented. No clinical accuracy or clinical-readiness claim is made. No engineering blocker remains for the tested local Kannada WAV-to-Hindi demonstration.
