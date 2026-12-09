# Development and research workflow

Current Stage 3B handoff: use [the speech integration guide](STAGE3B_RESULTS.md) for the working local Kannada WAV/confirmation/Hindi-review demo, launches, genuine measurements and pending speaker-recording steps. Older handoff/verification paragraphs below are dated milestone records. Stage 3B explicitly supersedes earlier microphone/Flask-ASR deferrals; Hindi ASR and TTS remain deferred.

This document interprets the request to create the workflow as a repository development process plus automated scaffold checks. It does not schedule an automation or deploy a service.

```mermaid
flowchart TD
    Task[Select a staged task] --> Scope[Map to approved requirement IDs]
    Scope --> Questions[Resolve only decisions needed for this stage]
    Questions --> Build[Implement a small change]
    Build --> Verify[Run relevant model-free checks]
    Verify --> Evidence[Record evidence and limitations]
    Evidence --> Review[Review scope, data and readiness claims]
    Review --> Next[Proceed to next stage]
```

## Local setup and checks

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m flask --app bhasha_bridge:create_app run --host 127.0.0.1
```

Open `http://127.0.0.1:5000`. Stop the server with Ctrl+C. This serves an inactive shell and `/health`; no inference providers are configured. Flask's development server is for local development.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
git diff --check
```

On macOS/Linux use `.venv/bin/python` for the same commands. Dependencies are bounded in `pyproject.toml`; this scaffold does not claim a fully locked environment. Freeze and record the actual dependency/model revisions when preparing reproducible experiments.

## Per-task procedure

1. Read the spec and current stage. Name relevant R/Q IDs in the change description. Treat lecture content as supporting context only.
2. Check existing files and changes. Use a `codex/` branch when creating a branch; do not discard another person's work.
3. Resolve stage-specific decisions. A hardware/model-download decision does not block documentation or model-free scaffolding.
4. Implement the smallest useful stage. Use injected fake providers only in explicit tests, never as apparent working inference in the app.
5. Run relevant checks. Tests must not access networks, GPUs, weights or raw datasets. When models are later added, keep optional manual integration/benchmark checks separate from CI.
6. Review for scope drift, unverified dataset targets, accidental recordings/checkpoints, secrets and inaccurate readiness claims.
7. Update implementation status, report checks and remaining limitations. Do not present the presence of a file or a provider stub as feature completion.

## Automated checks

`.github/workflows/ci.yml` runs on pushes, pull requests and manual dispatch. It installs only the lightweight package, runs unit checks and compilation, checks dependency consistency and whitespace. It performs no model or dataset acquisition, inference, publishing or deployment. A workflow file is not proof that remote CI has run.

## Data and model workflow (later tasks)

1. Confirm dataset/model license, access, revision, hardware and storage before explicitly obtaining artifacts. Never add checkpoint fetching to installation or app import.
2. Use fictional utterances and explicit speaker consent; keep consent evidence separate from public data. Verify target text and glossary entries with speakers/native reviewers before marking them usable.
3. Populate the seven deck-defined metadata fields; the schema checks structure, not consent, truth or translation correctness. Decide consent/verification recordkeeping under Q03 before collection.
4. Freeze test split and reference/glossary versions, then run paired baseline/protected experiments with identical inputs/settings. Keep raw artifacts outside Git.
5. Save aggregate reproducible results with configuration and limitations; report negative/null results. No performance numbers are supplied in the scaffold.

## Current handoff

Stages 0 and 1 are complete. The user approved checkpoint acquisition and completed gated access; real bidirectional inference and explicitly authorized Flask text-provider integration succeeded. See [actual results](BASELINE_RESULTS.md) and [current run commands](WSL_SETUP.md). No approval is pending for the completed snapshot. Stop until the user requests another stage. Microphone capture, speech inference, confirmation state and glossary protection remain unimplemented.

## Stage 0 verification record

Verified locally on 2026-11-21 using Windows, Python 3.14.7 and Flask 3.1.3:

- Editable installation of the lightweight package succeeded in `.venv`.
- All five unit checks passed, also with resource warnings treated as errors.
- Python compilation and `pip check` passed.
- A brief localhost HTTP smoke check returned 200 for `/`, `/health` and the stylesheet; health reported `inference_ready: false`. The temporary server was stopped afterward.
- Metadata headers were empty and matched the seven required schema fields; JSON parsed successfully. Documentation links and whitespace in all initial scaffold files were checked.
- No model checkpoints or datasets were downloaded. The other CI Python versions and remote GitHub Actions execution have not been verified locally.

Stage 0 is complete. These checks establish scaffold behavior only; they supply no ASR, translation, speech or research performance evidence.

## Phase 2 verification record

On 2026-11-21, the existing Windows environment passed 27 model-free checks, including all five Phase 1 checks, Python compilation and dependency consistency. Explicit integration discovery skipped the real-model test because it was not opted in. CLI help and unavailable-provider behavior were checked in real processes; no translated text was fabricated. No AI packages or checkpoints were installed. Full commands, file inventory, compatibility evidence and remaining approval/environment gates are in [the baseline guide](TRANSLATION_BASELINE.md). Stage 1 remains partial until genuine inference succeeds in both directions.

## WSL setup verification record

On 2026-11-22 the installed Ubuntu WSL2 environment received managed Python 3.12.16 and isolated CPU model dependencies. Imports, a CPU tensor check, both-direction standard preprocessing, all 27 existing tests, compilation and dependency consistency passed. Windows-to-WSL HTTP checks of the unchanged Flask root/health/CSS returned 200; the temporary server was stopped. Real integration discovery skipped its opt-in test. Gated config metadata returned 401 and no HF credentials were available. The [version freeze](../requirements/model-cpu-py312.lock.txt), [credential-free report](verification/WSL_ENVIRONMENT_2026-11-22.json) and [current setup guide](WSL_SETUP.md) preserve evidence. No checkpoint, real translation or model-performance result is claimed.

## Stage 1 real execution and integration completion

Later on 2026-11-22 the user completed authentication/gated access and explicitly approved acquisition. The approved immutable snapshot downloaded once into Linux; safetensors SHA-256 matched Hub metadata. The unchanged pretrained model generated all 14 fictional probe outputs, with 13.53 s initial load, 1.25-3.44 s text inference and 1276.55 MiB peak process RSS. No dependency/model compatibility patch was required. Flask text integration reused a lazy provider, retained the original design and left speech controls disabled. Windows browser and HTTP checks confirmed real translations in both directions and truthful text/speech readiness. All 37 model-free tests passed on Windows and WSL, and all three opt-in real integration tests passed. [The report](BASELINE_RESULTS.md) contains actual outputs, limitations and evidence. Stage 1 is complete; native/clinical review and later stages remain outstanding by design.

## Stage 2 glossary experiment record

The user explicitly requested modular glossary assistance, consistency warnings and paired evaluation. The same offline checkpoint produced 80 real translations over 40 synthetic inputs in alternating arm order, with no dependency/model changes. Original baseline input/output behavior remains intact. [The result report](STAGE2_RESULTS.md) includes all mode differences, suspected false positives and persistent failures; no professionally reviewed accuracy is claimed. [Design/setup](STAGE2_DESIGN.md) documents the provisional schema, matching/rules, failure policy, UI indicator and exact rerun commands. Next work is human adjudication and independently held-out validation.

## Stage 2.5 evidence preservation and review export

Use `python scripts/prepare_stage25_review.py --output-dir <fresh-directory>` in the existing venv. It validates frozen input/result/glossary hashes and complete unique pairs, retains source/model strings and original warnings, and adds separate current-checker warnings and blank human fields. Never regenerate over review annotations. Stage 2 metrics/outputs stay unchanged. [The analysis](STAGE25_ANALYSIS.md) and [review procedure](REVIEW_GUIDE.md) distinguish automatic observations from qualified judgments; `reviewed` and `adjudicated` must be entered only after actual review. No ASR/TTS work starts until the next explicit request.

## Stage 3A feasibility record

Inspected official monolingual Hindi/Kannada and 600M multilingual IndicConformer options; recorded pinned revisions/file sizes and authenticated 403 metadata checks without downloading weights. Created a separate Linux Python 3.12 preparation environment rather than altering the working translator. Real SciPy preprocessing on non-speech signal fixtures passed; those fixtures are not speech evidence.

[ASR_FEASIBILITY.md](ASR_FEASIBILITY.md) records the ~523 MB Kannada-first recommendation, unresolved NeMo/Python/CPU risks, candidate dependency pins, audio validation, reference normalization, actual verification and explicit new-model approval/access gate. No ASR result or clinical performance claim is made. Existing review data and text functionality remain intact.

## Stage 3A approved real Kannada execution, 2026-12-08

The user's explicit approval and accepted gate enabled pinned acquisition and checksum/reuse verification. The isolated NeMo CPU CTC runtime genuinely transcribed three licensed FLEURS Kannada clips with exact publisher references. [Results/commands/limitations](ASR_RESULTS.md) document WER/CER, measured loading/latency/RSS, the PyArrow ABI correction and all actual outputs. No weights, fabricated speech, raw audio or credentials were added to Git. No vendor/model patch was needed.

All 71 model-free tests passed separately in three environments, plus two opt-in real ASR and four existing real MT integrations; compilation and all dependency checks passed. Preserve the JSON/manifest and generated summary as this dated diagnostic; reruns must use fresh result paths. Review remains pending and clinical metrics null. Flask stays text-only, speech controls disabled and health ASR/TTS unconfigured. Stop after this Kannada feasibility milestone until the next user instruction.

## Stage 3B workflow and evidence preservation

The user authorized persistent Kannada ASR and Flask/browser integration. Execute the standalone unreviewed research probe before persistent/interactive changes; keep that benchmark explicitly separate from the user-confirmed API. Persistent/integration measurements must preserve raw ASR, confirmed text, original Hindi output, mode, warnings and timing; programmatic test confirmation is not a human clinical review. Save new reports to fresh paths. Never tune references or silently repair output to improve measured scores.

Run the complete model-free Python suite in Windows/WSL, built-in Node recorder tests (`node --test tests/test_speech_frontend.cjs`), compilation and pip checks. Default tests never load/download models. WSL additionally exercises real private-socket lifecycle without loading weights. Optional real ASR/MT/live HTTP tests require their explicit flags and existing approved artifacts; run heavyweight suites serially with duplicate application models stopped. CI includes only model-free checks and has not been executed remotely here.

For the 9 December recording session, first obtain voluntary permission and check the [18 draft prompts](recording_kit/README.md); retain actual consent/audio privately, use pseudonymous references, verify transcripts by listening, and keep healthcare scoring pending until actual suitable references and independent annotations exist. Neither a draft prompt nor a UI review checkbox constitutes a verified reference. No Hindi ASR/TTS/new-model milestone begins automatically.
