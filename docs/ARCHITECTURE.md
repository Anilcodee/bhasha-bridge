# Proposed repository architecture

Current architecture status (2026-12-09): full bidirectional `hi <-> kn` speech-to-speech cascade is implemented and verified with real models in WSL ([Stage 4 results](STAGE4_CASCADE_RESULTS.md)). `SwappableAsrManager` keeps one active IndicConformer language model loaded per worker, `LocalVitsSynthesizer` runs behind a strict `reviewed_for_communication` confirmation gate (`POST /api/speech/<turn_id>/synthesize`), `medical.v2.json` holds 100 provisional concepts (preserving frozen `medical.v1.json`), and `evaluation/{metrics,utterances,cascade}.py` implements `BLEU`, `chrF++`, preservation, and R10 validation.

Current Stage 3B status (2026-12-08): the Kannada speech-to-Hindi text branch below is implemented and exercised with real WAVs. [Integrated evidence and launch commands](STAGE3B_RESULTS.md).

```mermaid
flowchart LR
    Browser[Local browser: PCM recording or WAV] --> Web[Flask in IndicTrans2 environment]
    Web -->|private Unix socket: bounded WAV| Worker[Persistent Kannada CTC worker in NeMo environment]
    Worker -->|actual Kannada text| Edit[Edit transcript and explicitly confirm]
    Edit --> MT[Existing IndicTrans2 + TranslationPipeline]
    MT --> Checks[Existing provisional glossary warnings]
    Checks --> Review[Edit and review Hindi; no TTS]
```

ASR and MT environments remain incompatible and separate; neither is reinstalled/merged. `asr_worker.py` owns one lazy local Kannada recognizer. `asr_client.py` uses standard-library HTTP over an owner-private Unix socket (0700 directory/0600 socket), bounded responses and timeouts. `launch_speech.py` owns only the children it creates, waits for startup, reuses a compatible pre-existing worker and cleans up owned processes on exit. No app import or create_app starts workers/models or acquires artifacts.

`speech.py` contains owner-scoped, expiring, bounded turn state. `speech_api.py` validates WAVs, source permission, JSON, cookie ownership and revisions; transcription creates an awaiting-confirmation turn without invoking MT. Explicit confirmation passes corrected text to the unchanged translation pipeline. Hindi review retains model output separately from human edits. Transcript/mode edits invalidate translation/review; Hindi edits invalidate its review. Browser generations guard stale asynchronous results, and the backend independently enforces state/revision checks. No TTS endpoint exists.

A shared Flask inference lock serializes worker ASR and all MT calls, including legacy text translation, with four CPU threads per environment. The worker serializes its own requests. Independent clients must also avoid deliberately issuing concurrent model work; there is no cross-process machine-wide scheduling guarantee. Measurement scripts run sequentially, with web/worker memory sampled together. The complete original cascade remains unavailable, so `inference_ready` stays false and `speech_text_ready` describes only the implemented branch.

`static/speech.js` and `pcm-capture.js` add explicit mic permission, mono PCM16 capture, 30-second automatic stop, preview, optional user-save, discard and confirmed translation/review. `audio.inspect_wav` performs lightweight format/bound checks in Flask; the existing ASR environment performs actual conversion/resampling. Raw audio is not archived by Flask. NeMo's necessary temporary WAV is removed on normal success/error paths. Turn text is in RAM only (16 turns, 600-second access expiry, opportunistic purge), not a session/patient database. Existing text UI, glossary sources and frozen review data are retained.

Status: engineering architecture implementing the deck's selected stack; see `PROJECT_SPEC.md` for authority and requirement IDs. Phase 1 delivered the shell/contracts. Phase 2 completed real local IndicTrans2 inference and explicitly authorized Flask text integration for R01-R03. See [the real results](BASELINE_RESULTS.md). The diagram below still describes the future speech pipeline, not current speech capability.

2026-12-08 status: standalone Kannada ASR CPU CTC is now real and measured in a separate Linux process/environment. It is not wired to Flask or the diagram's cascade. [ASR evidence and commands](ASR_RESULTS.md). Existing glossary/review functionality remains unchanged.

## Runtime design

```mermaid
flowchart LR
    UI[HTML/JS: select hi to kn or kn to hi] --> Audio[Short mic turn]
    Audio --> ASR[IndicConformer adapter]
    ASR --> Text[Recognized text for verification]
    Text --> Mode{Experiment mode}
    Mode -->|baseline offline| BaselineMT[Unmodified IndicTrans2]
    BaselineMT --> BaselineTTS[TTS for offline control]
    Mode -->|protected| Protect[Verified glossary protection]
    Protect --> MT[IndicTrans2 adapter]
    MT --> Restore[Restore and check protected terms]
    Restore --> Confirm[On-screen text confirmation]
    Confirm --> TTS[Indic TTS or open fallback adapter]
    TTS --> Playback[Listener-language audio]
```

The diagram shows the proposed interactive path and a separate offline control branch. The offline control uses unmodified ASR -> MT -> TTS and bypasses protection, restoration and confirmation; its recognized text is not human-corrected before scoring. Both directions use the same interfaces with explicit language parameters (R01-R08). Native model libraries and language-code mapping belong inside adapters; a small deterministic service will later coordinate calls. This is a fixed pipeline, with no autonomous decision maker.

Confirmation must be enforced by the eventual backend as well as the UI: no TTS from an unconfirmed or stale turn. Editing recognized or translated text must invalidate confirmation and any dependent output. Exact state storage and editing semantics remain Q08; the initial scaffold has no turn service or speech endpoint.

## Repository layout

```text
.github/workflows/ci.yml       Lightweight install and checks, no models
AGENTS.md                     Scope and contributor/agent instructions
README.md                     Setup, status and navigation
pyproject.toml                Lightweight Flask package configuration
docs/
  PROJECT_SPEC.md             Approved requirements with slide references
  ARCHITECTURE.md             This proposal
  IMPLEMENTATION_PLAN.md     Stages and acceptance evidence
  WORKFLOW.md                 Development and research workflow
src/bhasha_bridge/
  __init__.py                 Flask app factory and shell/status routes
  contracts.py                ASR, translation and TTS interfaces
  providers/indictrans2.py     Optional lazy local-only MT adapter
  translate.py                Standalone text CLI with separate metadata/timing
  templates/index.html        Text-only controls when configured; speech disabled
  static/styles.css          Original layout/palette with text action styling
  static/translation.js      Text POST flow and stale-output handling
  glossary/README.md          Term-protection implementation boundary
  evaluation/README.md        Offline comparison implementation boundary
data/
  README.md                  Data/consent and verification rules
  templates/utterances.csv   Header only, no verified examples
  templates/glossary.csv     Proposed header only
  schemas/utterance.schema.json  Proposed structural contract
tests/test_app.py             Shell, readiness and provider failure checks
tests/test_indictrans2.py      Model-free adapter/loader checks
tests/test_translate_cli.py    Model-free CLI checks
tests/integration/            Explicit opt-in real model probes
requirements/model-cpu-py312.txt  Separate proposed Linux model dependencies
requirements/model-cpu-py312.lock.txt  Full tested installed CPU package versions
scripts/run_wsl_text_server.sh    Existing environment/snapshot local launcher
scripts/run_baseline_probes.py    Real fictional-input diagnostic, no adaptation
```

The text adapter now lives in `src/bhasha_bridge/providers/`; future coordination belongs in `pipeline.py`. Browser microphone capture and confirmation logic will be added only in their authorized stage. A separate SPA, database, message broker, vector store and orchestration framework are not needed for this scope.

## Separation of concerns

| Boundary | Responsibility | Initial state |
| --- | --- | --- |
| Flask web layer | Render interface, validate text requests and report state | Root, health and POST text translation; no speech endpoints |
| Provider contracts | Language direction, ASR/MT/TTS method signatures and explicit unavailable error | Typed interfaces and unavailable translator |
| Model adapters | Load chosen local revisions explicitly, map languages, infer without domain policy | Real MT adapter/CLI executed on pinned local weights; ASR/TTS deferred |
| Glossary | Verified aliases, deterministic protection/restoration, fail on unresolved terms | README/header only |
| Pipeline | Select experiment mode; sequence providers; enforce confirmation for interaction | Deferred |
| Evaluation | Same inputs/providers/settings across arms; independent stage and cascade measurements | Protocol outline only |
| Data | Fictional consented recordings and verified text, excluded raw artifacts | Header/schema only |

## Operational choices still to resolve

Default development binding is localhost. No patient records, utterance logging, persistent sessions or deployment configuration are added. Audio conversion, speech adapters and retention are future-stage decisions. Configuration must not cause downloads on app startup. Health reports full speech `inference_ready: false` separately from `translation_ready` and MT configured/ready/error/unconfigured state.

## Stage 1 isolation

The CLI constructs `IndicTrans2Translator` directly; configured Flask creates one lazy instance in `app.extensions["translator"]`. Neither path imports AI libraries or loads weights until a valid request. Optional model dependencies remain in a separate requirements file/Linux environment; lightweight Flask dependencies are unchanged. `_load_runtime` uses local files and explicit custom-code trust. Both Hugging Face loaders use `local_files_only=True`; no loader accepts a Hub ID as a fallback for a missing directory.

Each provider instance reuses one tokenizer/model under a lock. Per-request processors avoid stale standard entity mappings on failed calls. Pretrained weights and domain behavior are unmodified. `translate` retains the existing string-returning interface; `translate_measured` additionally reports separate load and text-inference timings for CLI/API. No recording, speech playback or confirmation state was added. See [baseline notes](TRANSLATION_BASELINE.md).

The tested Linux environment runs on WSL2 Ubuntu 26.04.1 using the same checkout mounted at `/mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge`. Dependencies, cache, credentials and checkpoint reside in Linux, separate from Windows `.venv`; see [current WSL setup](WSL_SETUP.md). With the user's explicit authorization, `POST /api/translate` and a text action were added while preserving the original layout and inactive speech controls. This does not extend to speech integration.

## Text web boundary

`POST /api/translate` validates JSON, language direction, 16 KiB request/2000-character limits and the adapter's token limit. It returns the actual generated string and timings; no text is retained/logged. Invalid input is 400, oversized requests 413, non-JSON 415, unavailable runtime 503 and inference failure 502. Internal exception text is not exposed. The UI uses text values, clears obsolete output after edits and declines stale in-flight results. One valid translation establishes MT readiness; later errors update health explicitly and successful retries recover it. The full cascade readiness stays false until future speech stages actually exist.

## Stage 2 glossary/safeguard extension

The explicit user request now enables `TranslationPipeline` around the same `Translator` instance. The default baseline sends unmodified source text to the existing provider; assisted mode normalizes only explicitly matched English/code-mixed aliases into provisional source terms. Both run the same post-output heuristic checks without repairing meaning. The pipeline lazily loads the packaged versioned glossary; no AI library or model load was moved to startup.

`glossary/__init__.py` validates/matches, `medical.v1.json` contains 50 provisional concepts, `safeguards.py` reports span-bearing warnings, and `pipeline.py` exposes modes and change provenance. The web API preserves prior fields and adds warnings/mode/review metadata. The frontend retains layout and inactive speech controls, adds mode selection, warnings, matched terms and a local review checkbox. Placeholder helpers are experimental and disabled after real corruption failures. Details: [schema/policies](STAGE2_DESIGN.md), [paired evidence](STAGE2_RESULTS.md).

## Stage 2.5 review export and warning provenance

`evaluation/review.py` joins frozen dataset/result pairs with strict key/input/hash validation, exports UTF-8 CSV with original and replayed evidence separated, and leaves independent per-mode human judgments blank. `scripts/prepare_stage25_review.py` creates a fresh directory and refuses existing exports to protect reviewer edits. `safeguards.py` version 2.5.0 recognizes additional explicit negation forms, uses Indic mark-aware number-word boundaries and adds unresolved-marker/negation-count warnings. The pipeline adds `checker_version`; provider, glossary and generated output are unchanged. Existing API/UI remain compatible. See [analysis and limits](STAGE25_ANALYSIS.md).

## Stage 3A isolated audio/ASR boundary

`audio.py` validates bounded local integer PCM WAV, averages stereo and optionally uses SciPy polyphase resampling to mono 16 kHz PCM16. `providers/indicconformer.py` implements `SpeechRecognizer` with explicit Hindi/Kannada selection and one local monolingual checkpoint per lazy instance; CLI processes separate ASR memory from Flask/MT. It restores local archives only, never obtains weights. Real restoration/output shape is unverified until approval/access.

`transcribe.py` provides a standalone file CLI; `evaluation/asr.py` and `scripts/evaluate_asr.py` prepare reference-based WER/CER and real-run latency/RSS reporting. No audio route, recording button, TTS or automatic cascade was added. Existing Flask still reports ASR unconfigured. Separate ASR preparation venv is required by a confirmed NeMo/translation dependency conflict. See [source pins and gate](ASR_FEASIBILITY.md).

### Verified execution boundary, 2026-12-08

The approved local Kannada archive now restores in the isolated ASR venv; the public BPE-aware decoder switch selects CTC. The adapter handles the pinned fork's `(best_texts, all_texts)` output through its explicit best branch and retains lazy reuse/strict errors. Optional evaluation verifies WAV hashes and records model/runtime provenance, actual transcripts, load/inference timings, edit denominators and process RSS. A separate explicit downloader checks authentication and immutable checkpoint hash, reusing valid files; neither import/startup/tests nor inference performs acquisition. `scripts/summarize_asr.py` renders the saved evidence without loading models. [Actual compatibility and limitations](ASR_RESULTS.md). No Flask, pipeline, glossary or UI implementation change was required.
