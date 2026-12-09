# Bhasha Bridge project specification

Status: scope baseline derived from the approved mid-semester deck on 2026-11-21.
An approved requirement describes the intended project, not a completed implementation.

Current implementation update, 2026-12-09/10 (Stage 4 + Custom Kannada & Eka Hindi Clinical Evaluations): after user setup/download approval, all real models (`IndicTrans2`, Kannada + Hindi `IndicConformer` CTC, and `MMS-TTS` VITS Hindi + Kannada) were acquired and executed locally in WSL (`docs/STAGE4_CASCADE_RESULTS.md`). Live bidirectional Flask turns (`kn->hi` and `hi->kn`), confirmation-gated TTS playback (`inference_ready: true`), standalone Hindi ASR (`18.18%` WER / `11.11%` CER), and paired `FLEURS` cascade `chrF++`/`BLEU` evaluations succeeded. Furthermore, both the consented 100-sentence fictional Kannada study (`KN_S01`, `docs/CUSTOM_KANNADA_EVALUATION.md`) and a 40-clip `Eka Medical ASR` Hindi clinical dialogue benchmark (`docs/EKA_HINDI_EVALUATION.md`: `+11.11` pp glossary preservation gain over confirmed baseline, `29.17% -> 40.28%`, vs. `11.11%` raw ASR cascade) are complete. Custom team-recorded Hindi audio (`R09`), verified native Hindi target translations for the 100 Kannada lines (`R08`/`R10`), and clinical sign-off of the 100 provisional glossary concepts (`R04`) remain pending.

Current implementation update, Stage 3B, 2026-12-08: the user explicitly authorized persistent Kannada ASR and browser/Flask speech-to-Hindi integration with transcript confirmation and output review (R01/R02/R05-R08). Real licensed WAVs exercised the integrated pipeline, while Hindi ASR and TTS remain excluded. [Actual results and limitations](STAGE3B_RESULTS.md). The user deferred healthcare audio scoring until a visiting speaker voluntarily agrees and actual recordings/references exist; the 18-scenario kit is a pending draft, not verified data. Earlier dated paragraphs are historical milestones.

Current implementation update, 2026-12-08: Stage 2 glossary and Stage 2.5 review readiness are complete as engineering milestones; clinical review remains pending. Explicitly approved Stage 3A Kannada acquisition and real standalone CPU CTC feasibility now succeeded on three licensed FLEURS clips. [Measured results and limitations](ASR_RESULTS.md). Hindi ASR, Flask speech integration, microphone capture and TTS remain unimplemented. Earlier dated status paragraphs below are historical evidence, not the current readiness statement.

Implementation update, Phase 2, 2026-11-22: Stage 0 and **Stage 1 are complete**. The user approved the pinned IndicTrans2 acquisition and Flask text integration. The actual model executed locally in the isolated WSL Python 3.12.16 CPU environment on 14 fictional probes in both directions, and the CLI/API/browser checks passed. Weights stay in Linux, outside Git; 37 model-free tests passed on Windows and WSL and three real-model integration tests passed. See [actual outputs/performance/limitations](BASELINE_RESULTS.md), [model notes](TRANSLATION_BASELINE.md) and [execution commands](WSL_SETUP.md). No ASR, TTS, glossary protection, controlled research evaluation or clinical validation was completed. These implementation notes do not alter the approved requirements or historical deck status below.

## Authority and evidence

1. The user's explicit instructions govern this task and subsequent scope changes.
2. **Bhasha Bridge - Mid-Semester Presentation Deck.pdf** is the authoritative project scope source. References below use physical PDF pages 1-8.
3. `D:/College Course/5th sem/CM/lectures.zip` contains supporting course references only. Lecture topics and instructions do not add product requirements.
4. Architecture choices and assumptions in this repository are proposals, not additional approved features.

Source location: `C:/Users/acer/Downloads/Bhasha Bridge - Mid-Semester Presentation Deck.pdf`.
SHA-256: `f193bbfd3b88ddb1a0d9df8b185ed6c18e145f28b63e53615ec49a6e343c4b37`.
All eight pages were text-extracted and visually inspected. Kannada sample targets on p.6 are explicitly **to verify**; extraction also contains damaged glyphs, so they must not be copied into verified fixtures automatically.
The p.1 rubric mentions a slide 9, but the actual PDF has eight pages and team ownership is on p.8. Physical page references resolve this discrepancy.
The lecture ZIP was inventoried, not interpreted as a requirements source or extracted into the repository. External access/model claims below are deck claims, not newly verified availability guarantees.

## Purpose and research question

Bhasha Bridge is a bidirectional speech interpretation aid for an ASHA healthcare worker and a community member who do not share Hindi or Kannada (pp.1-3). It supports communication about symptoms, medication instructions and follow-up; it does not generate medical advice or schedule visits as an application feature.

Hypothesis: a speaker-verified trilingual healthcare glossary and deterministic term-protection layer improve medical-term preservation and clinical meaning accuracy over the unadapted pretrained pipeline on code-mixed Hindi/Kannada healthcare utterances (p.4). The project does not claim to outperform general commercial translation. Minimal or negative improvement must be reported honestly.

## Approved requirements

| ID | Requirement | Source |
| --- | --- | --- |
| R01 | Hindi to Kannada and Kannada to Hindi interpretation; English clinical words may appear inside either source language. English is a glossary/reference language, not a third conversation direction. | pp.2,6-7 |
| R02 | Cascaded speech pipeline using pretrained IndicConformer ASR, IndicTrans2 MT, and AI4Bharat Indic TTS or an open TTS fallback. No training from scratch is required. | pp.4,6-7 |
| R03 | Control: unmodified ASR -> MT -> TTS. Proposed: ASR -> glossary-protected MT -> on-screen confirmation -> TTS. Compare both on controlled inputs. | p.4 |
| R04 | Speaker-verified Hindi/Kannada/English glossary of approximately 100 ASHA symptom, medicine and dosage terms; deterministic term protection around MT. | pp.3-4,7-8 |
| R05 | Python and Flask backend; HTML/JavaScript interface with browser microphone capture through Web Audio API and two-way turns. | p.7 |
| R06 | Show recognized text for verification and translated text for on-screen confirmation before spoken output in the proposed flow. Dosage text requires confirmation before acting on it. Present the system as a communication aid. | pp.6-7 |
| R07 | Process short, single-turn utterances of roughly 5-10 seconds; preload models in memory during inference to reduce latency. | p.7 |
| R08 | Evaluate ASR WER and CER; MT chrF++ and BLEU; primary metric medical-term preservation rate (percentage of clinical entities preserved); end-to-end turn latency in seconds. Benchmark ASR and MT independently as well as the cascade. | pp.4,7 |
| R09 | Custom recordings use 100% fictional clinical scenarios, explicit speaker consent and zero real patient records. Native verification is needed for target text. | pp.5-6,8 |
| R10 | Each custom item records audio_id, source_lang, speaker_region, verified_transcript, target_lang, verified_translation and clinical_category. | p.6 |
| R11 | Keep dialect evaluation as stretch work; core scope stays Hindi/Kannada with code-mixed clinical words. | p.7 |

## Approved plans and reported status

These are intended work or deck-reported activity; no corresponding artifacts or results were present in the initial empty repository.

| Feature/workstream | Status reported by deck | Source |
| --- | --- | --- |
| ~30-50 fictional custom ASHA clips | Planned; Hindi recordings/consent and Kannada verification in progress | pp.5,8 |
| Code-mixed utterance authoring and ~100-term glossary | In progress | p.8 |
| ASR testing and MT baseline benchmarking | In progress | p.8 |
| Hindi/Kannada speech synthesis | Planned | p.8 |
| Two-way Flask UI and text confirmation | Planned | p.8 |
| Quantitative evaluation harness | Planned | p.8 |
| Research, verification and deck preparation | Reported done; this does not imply working software | p.8 |

## Dataset roles and limitations

| Dataset | Approved role | Deck access/status and limitation (p.5) |
| --- | --- | --- |
| Team custom ASHA set | Primary end-to-end hypothesis test | Planned 30-50 clips; Hindi, Kannada and English code-mixing; no public Kannada medical speech found by the team |
| Google FLEURS (`hi_in`, `kn_in`, `en_us`) | Clean ASR/MT baseline and controlled WER | Open on Hugging Face; read speech, general domain |
| IndicVoices (Hindi/Kannada) | Conversational ASR check | Gated, access requested; regional spontaneous speech, non-medical |
| Eka Medical ASR (Hindi/English) | Medical entity/term ASR benchmark | Open on Hugging Face; no Kannada audio |
| Samanantar | Isolated text MT evaluation | Open via AI4Bharat; verify language pairing/alignment before sampling |
| Doctor-Patient Indic Speech GitHub repository | Metadata schema reference only | Team reports only nine clips; excluded as benchmark |

Fictional example categories on p.6: symptom and duration, code-mixed vitals, medication dosage, and follow-up inquiry. These examples do not authorize clinical decision support. Their Kannada targets remain unverified.

## Proposed engineering assumptions

These choices enable a small scaffold and may change without expanding product scope:

- A local development Flask application, one repository, Python 3.11 or newer and a `src/` package layout. No deployment target is implied.
- Explicit `hi`/`kn` direction selection, mapped to model-specific codes inside future adapters; no automatic language detection.
- Interfaces separate ASR, MT, glossary and TTS work. The initial scaffold has no model implementations, downloaded weights, inference service or fabricated translations.
- No patient/session database, user accounts, analytics or retained microphone recordings in the initial scaffold.
- Only consented, fictional, verified dataset rows become evaluation references. A proposed JSON Schema/header template defines structure without claiming verification or supplying clinical translations.
- Baseline output is evaluated offline; the eventual interactive flow always uses confirmation. Exact transcript-edit/retranslation behavior needs design before implementation.
- Model setup and dataset acquisition will be separate, explicit steps after compatibility, license, access, hardware and storage checks. Scaffold setup must never fetch weights.

## Unresolved questions

| ID | Decision needed | When it matters |
| --- | --- | --- |
| Q01 | Exact model variants/revisions, licenses, access approvals, RAM/VRAM and CPU/GPU budget? Which open TTS fallback if needed? | Before model integration/download |
| Q02 | Audio sample rate, channel count, browser encoding and conversion path? | Before microphone/ASR integration |
| Q03 | Who signs off the trilingual glossary and Kannada targets, and how are verification and consent evidence recorded without personal data? | Before accepting evaluation items |
| Q04 | What deterministic protection strategy handles inflections, aliases, numbers and restoration failures? | Before glossary implementation |
| Q05 | How are clinical entities annotated and preserved scored, with what denominator, alias rules and human clinical-meaning rubric? | Before evaluation harness |
| Q06 | What test split, speaker separation, sample balance and treatment of glossary development data prevent leakage? | Before benchmark collection is finalized |
| Q07 | What acceptance thresholds apply to accuracy and latency? Does latency include human confirmation time? | Before benchmark protocol freeze; report model and user time separately as a proposal |
| Q08 | Can users edit transcripts/targets, how does editing invalidate confirmation, and what retry flow follows failed confirmation? | Before interactive implementation |
| Q09 | What deployment/offline expectations, retention limits and accessible device/browser targets apply? | Before deployment planning |

No quantitative target or claim of clinical suitability is invented by this specification.

## Boundaries

The user's explicit exclusions apply: **no FHIR, SNOMED CT, RAG, autonomous agents or unrelated healthcare features unless explicitly requested**. Also outside the approved scope: diagnosis, treatment recommendation, prescribing, patient records/EHR integration, all-language coverage and production clinical deployment. References to symptoms, medications and follow-up are interpretation content, not standalone healthcare workflows.

First-task deliverables are this spec, repository instructions, an architecture proposal, a staged implementation plan, a development/check workflow and a minimal scaffold. Complete application implementation, training, model checkpoints and bulk dataset downloads are deferred.

## Source workstream ownership

The deck (p.8) assigns Rishi Sharma to research/verification/deck, Parth Verma to Kannada verification, Anil to Hindi recordings/consent, Saikou Jaiteh to code-mixed utterances, Rohan Yadav to glossary curation, Aaditya Kumar to ASR testing, Prateek Sharma to MT benchmarking, Saksham Mishra to TTS, Chaitanya Satsangi to the Flask UI, and Harshit Singhal to evaluation. These are source assignments, not evidence of repository completion or authorization to contact team members.

## Explicit Stage 2 scope update (2026-11-22)

The user's new request advances the medical glossary/safeguard/comparative text work ahead of the deck's speech stages, with ~50 candidate concepts and at least 40 synthetic test sentences. This user milestone is called **Stage 2 glossary**, distinct from the original plan's Stage 2 ASR. R03/R04/R08 guide it, but provisional candidates do not fulfill R04's eventual speaker-verified ~100-term glossary. Antibiotic/AMR statements are synthetic translation content explicitly requested by the user, not prescribing or resistance prediction features.

Implementation and a real paired diagnostic are complete; professional term review, independent references, clinical improvement and warning precision remain unresolved. All terms are provisional; the original baseline model remains unchanged. See [design](STAGE2_DESIGN.md) and [evidence/limits](STAGE2_RESULTS.md). Speech, external ontologies, RAG and autonomous agents remain excluded.

## Stage 2.5 user-requested review readiness (2026-11-22)

The user authorized error analysis, export of all recorded Stage 2 cases with blank reviewer judgments, warning-only software regressions and reviewer guidance before the next speech milestone. This implements review readiness for R03/R04/R08, not expert clinical validation. Stage 2 source data, glossary, model outputs and metrics remain frozen. Checker 2.5.0 warnings are versioned and replayed separately; no silent clinical repairs are allowed. See [analysis](STAGE25_ANALYSIS.md), [review CSV](review/stage25/translation_review.csv) and [review procedure](REVIEW_GUIDE.md). No ASR/TTS implementation is included.

## Stage 3A user-requested ASR feasibility (2026-11-23)

The user now authorizes local Hindi/Kannada ASR feasibility, audio preparation and model-free adapter/evaluation work (R01/R02/R07/R08, Q01/Q02), stopping before new checkpoint download approval. The proposed first model is the 120M-encoder Kannada monolingual IndicConformer with CPU CTC; Hindi follows only where feasible and approved. See [feasibility evidence and risks](ASR_FEASIBILITY.md). No checkpoint has been acquired, genuine ASR performed or clinical accuracy established. The isolated preparation environment leaves working translation and pending human review unchanged. TTS remains excluded.

### Explicit Kannada approval and execution update, 2026-12-08

The user accepted gated access and explicitly approved downloading only the pinned Kannada checkpoint. Its verified local CPU CTC inference and reference WER/CER/performance diagnostics now supply feasibility evidence for R02/R07/R08 and partially resolve Q01/Q02. The three general-domain publisher-reference clips do not meet R09/R10's custom clinical data/verification deliverable or establish clinical accuracy. Existing scope and pending human judgments are unchanged; Hindi downloads, microphone/Flask ASR and TTS are expressly deferred. See [actual evidence](ASR_RESULTS.md).

## Explicit Stage 3B scope and assumptions, 2026-12-08

The user subsequently authorized Kannada-only browser recording/WAV upload, a persistent isolated ASR worker, Flask orchestration, mandatory editable transcript confirmation, Hindi output review and genuine evaluation. This supersedes the prior microphone/Flask-ASR deferral only. Existing bidirectional MT and glossary modes are preserved; no new checkpoint, environment merge, Hindi ASR or TTS is authorized.

Engineering assumptions: owner-private Unix-socket IPC within WSL, localhost Flask, mono PCM16 browser capture with 30-second/20-MiB backend bounds, one inference operation at a time per Flask process, ephemeral cookie-owned/revisioned turns and no automatic audio archive. Text may reside in a bounded RAM store with a 10-minute access expiry; audio is discarded after processing except private NeMo temporary WAVs and explicit user saves. Q08 is partially resolved for transcript/Hindi edits and stale review invalidation; TTS confirmation behavior remains a future requirement. The full speech cascade is still incomplete.

The speaker's possible visit on 2026-12-09 is not consent. Native correction of the draft prompts, actual permission, recordings, transcript checking and independently reviewed clinical facts remain required for R09/R10 and clinical metrics. Technical FLEURS WER/CER and review-button tests do not establish clinical accuracy. See [the kit](recording_kit/README.md) and [Stage 3B evidence](STAGE3B_RESULTS.md).
