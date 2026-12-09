# Staged implementation plan

Current milestone (2026-12-09/10): **Full bidirectional speech cascade (`hi <-> kn` ASR, `IndicTrans2` MT, `medical.v2.json` 100 provisional terms, confirmation-gated `MMS-TTS` VITS playback, and `BLEU`/`chrF++` cascade evaluation) is implemented and verified on real checkpoints in WSL ([Stage 4 results](STAGE4_CASCADE_RESULTS.md)), the consented 100-sentence fictional Kannada recording (`KN_S01`) is evaluated ([Custom Kannada evaluation](CUSTOM_KANNADA_EVALUATION.md)), and 40 Hindi clinical clips from `Eka Medical ASR` are benchmarked `hi -> kn` ([Eka Hindi evaluation](EKA_HINDI_EVALUATION.md)).** Custom team Hindi recordings (`R09`), native Hindi reference targets for the 100 Kannada prompts (`R08`/`R10`), human review of `translation_review.csv` (`0/40`), and clinical sign-off on `medical.v2.json` (`0/100` reviewed) remain pending. Earlier historical milestone notes follow below.

Prior milestone: **Stage 3B Kannada speech-to-Hindi engineering demonstration implemented and genuinely executed**, with mandatory transcript confirmation and separate Hindi review. Healthcare recordings/native scoring and live-speaker microphone acceptance remain pending. [Results, measurements and run commands](STAGE3B_RESULTS.md). Historical stage statements below retain their dated scope.

The original numbered table preserves the deck's staged build plan (p.7). Stages 0 and 1 are complete; subsequent user milestones advanced glossary (Stage 2), review readiness (Stage 2.5) and standalone Kannada ASR feasibility (Stage 3A). Current status is recorded in those milestone sections below. The original two-language ASR integration stage remains incomplete. Requirements and open decisions refer to `PROJECT_SPEC.md`.

2026-11-22 completion: the user completed gated access and explicitly approved the checkpoint download. The same repository runs in the isolated WSL Python 3.12.16 CPU environment with the pinned pretrained model. Real outputs, timings/RSS, source hashes and browser evidence are in [BASELINE_RESULTS.md](BASELINE_RESULTS.md). No ASR, TTS or healthcare glossary was added; stop until the user requests another stage.

| Stage | Deliverable | Evidence needed to finish | Dependencies |
| --- | --- | --- | --- |
| 0: Scope and scaffold | Spec, AGENTS, architecture, workflow, Flask shell, provider interfaces, data templates and CI | Complete; original five checks preserved | Phase 1 complete |
| 1: Text baseline | Real local IndicTrans2 adapter/CLI and explicitly requested Flask text UI/API; fictional probes and opt-in integration tests | Complete: 14 real outputs, both directions, load/latency/RSS, Windows browser, 37 model-free checks per platform and three real integration checks | R01-R03; MT part of Q01 resolved for pinned CPU stack; no glossary modifications |
| 2: ASR integration | IndicConformer adapter and agreed audio input contract | Verified audio in both languages; independent WER/CER and transcription failure handling | R02,R07-R10; Q01-Q03 |
| 3: TTS integration | Hindi/Kannada synthesis adapter and playback boundary | Native-speaker intelligibility checks, artifact cleanup and clear synthesis errors; backend synthesis remains internal until confirmation gate exists | R02,R06; Q01-Q02 |
| 4: Two-way interface | Browser capture, recognized/translated text verification, confirmation and playback | Both directions end to end; reject stale/unconfirmed TTS server-side; corrections invalidate output; mic errors and short-turn behavior tested | R01,R05-R07; Q02,Q08 |
| 5: Healthcare glossary | Verified ~100-term trilingual map and deterministic protection/restoration mode | Verify aliases/native targets; tests for dosage/numbers, overlapping terms and failed restoration; control remains unchanged | R03-R04; Q03-Q04 |
| 6: Evaluation | Frozen paired control/protected runs and research report | WER/CER, chrF++/BLEU, term preservation and latency; independent ASR/MT plus cascade; honest null/negative results and limitations | R08-R10; Q05-Q07 |

Data curation can proceed alongside stages 1-5: team-record 30-50 fictional clips with explicit speaker consent, verify Hindi/Kannada references and split data before glossary tuning or test scoring. Track gated dataset access separately; missing access is not permission to substitute an unrelated feature.

## Phase 1 completion criteria (met)

- The source deck is read and every approved scope item has a page reference.
- Planned features, engineering assumptions and unresolved questions are separated.
- Setup runs the shell and checks without model packages, checkpoints or bulk data.
- UI controls clearly indicate unavailable functionality; health distinguishes web status from inference readiness.
- Data templates contain no real records or unverified clinical translations labeled as ground truth.
- Development workflow and CI are present; local check evidence is reported. Remote CI execution is not claimed until actually run.

## Phase 2 / Stage 1 completion gate (met)

The provider implements `Translator.translate(text, direction) -> str`, maps `hi/kn` to `hin_Deva/kan_Knda`, validates input, loads local models lazily and keeps errors explicit. The CLI and default tests need no AI libraries. See [the baseline guide](TRANSLATION_BASELINE.md) for dependency, hardware, license/access findings and exact commands.

The explicit download approval was received, and genuine Hindi->Kannada and Kannada->Hindi inference succeeded with revision, final dependencies, hardware, timing and peak process RSS recorded. The user's additionally authorized Flask text integration is complete, with one lazily reused provider and truthful readiness/errors. Stage 1's acceptance gate is met. Clinical/native review and later research metrics remain future work. Stop for the user's next instruction; do not start ASR, TTS or glossary implementation automatically.

## Evaluation design to resolve before implementation

Freeze a speaker-separated test set, glossary revision, model revisions and decoding settings before final comparison. Use the same test utterances in both arms and report results separately by direction, clinical category and code-mixing where sample counts allow. Keep glossary curation and held-out testing separate.

Define clinical entities, alias matching, denominator and human clinical-meaning review before scoring medical-term preservation. Record exact tokenization/normalization for WER/CER and metric configuration/signatures for chrF++/BLEU. Report ASR and MT independently to localize cascaded errors. Measure model/stage timing and end-to-end turn time, recording confirmation time separately if present; no arbitrary latency or accuracy threshold is assumed.

FLEURS, IndicVoices, Eka and Samanantar have the limited roles stated in the spec; none alone validates Kannada clinical interpretation. The nine-clip repository is a metadata reference only. General-domain results and the small fictional set must be reported with their limitations. Null or negative glossary gains are valid findings.

## User-requested Stage 2 glossary milestone (2026-11-22)

This milestone explicitly moves initial glossary/clinical consistency text work ahead of the original ASR/TTS sequence. It is separate from the original numbered Stage 2 ASR row above, which remains unstarted. Implemented: 50 provisional concepts, modular assistance/checks, baseline compatibility, frontend modes/review indicator, 40 synthetic sentences and 80 real paired outputs. See [results](STAGE2_RESULTS.md).

The engineering experiment is complete; the clinical hypothesis is not proven. Native/qualified review, independently annotated critical facts, suitable references and a held-out set are required before claiming terminology/clinical accuracy or warning precision. The candidate glossary does not count as the final verified ~100-term deliverable. No ASR or TTS starts automatically.

## Stage 2.5 completed: error analysis and evaluation readiness

Exported all 40 paired cases with 80 recorded outputs and blank/unreviewed per-mode judgments; identified every changed-output case, analyzed known failures and added focused software regression tests. Checker changes affect warnings only and are replayed separately from frozen Stage 2 metrics. Human scoring, reference verification and clinical warning adjudication remain outstanding. [Analysis](STAGE25_ANALYSIS.md) and [reviewer guide](REVIEW_GUIDE.md) describe the handoff. The user plans IndicConformer next; this task does not start it.

## Stage 3A ASR feasibility: preparation record, 2026-11-23

The user's new Stage 3A milestone begins the original plan's ASR work. Completed preparation: official-model comparison/pins and authenticated 403 checks, conflict analysis, isolated Python 3.12 preparation venv, bounded local PCM WAV conversion, lazy monolingual CTC adapter/CLI, reference WER/CER utilities and model-free tests. [Feasibility/commands](ASR_FEASIBILITY.md) record what is verified and what is pending.

Stop before weights: user approval and gated Kannada access are required. Full NeMo import/restore, licensed/consented speech with actual reference transcripts, real transcription, latency/RSS and descriptive ASR evaluation remain pending. Earlier translation checkpoint approval does not cover this download. No TTS or streaming milestone is started.

## Stage 3A Kannada CPU feasibility completed, 2026-12-08

The user explicitly approved the Kannada checkpoint and accepted gated access. Authenticated acquisition, SHA-256 and no-redownload reuse verification succeeded. The isolated official NeMo fork loads the unchanged real model on CPU with CTC; three public FLEURS Kannada clips and publisher references yielded WER 12.00%, CER 1.59%, 22.882 s initial load, 0.858–2.222 s inference and 1,682.36 MiB peak process RSS. An observed PyArrow/NumPy import incompatibility was fixed only in ASR by pinning PyArrow 16.1.0. [Results and commands](ASR_RESULTS.md) preserve all actual outputs and limitations.

71 model-free tests passed in each of Windows Flask, WSL translation and WSL ASR; two real ASR and four existing real translation integrations passed. The working MT/glossary/Flask implementation and unreviewed review data remain intact. General-domain three-clip feasibility is established; independent native references, clinical/code-mixed/noisy short-turn evaluation, Hindi and full ASR integration are outstanding. Stop here: no microphone/Flask ASR, Hindi model acquisition or TTS without the next instruction.

## Stage 3B user-authorized integration, 2026-12-08

Implemented incrementally after real Phase A offline success: persistent local Kannada ASR worker in its separate environment; private bounded IPC; Flask WAV upload/orchestration; browser recording controls; editable transcript confirmation; baseline/glossary MT and structured warnings; Hindi correction/review; revision invalidation; short-lived owner-scoped state; startup/shutdown/timeout handling. Repeated real turns reuse both models. Three live HTTP turns and six persistent technical turns preserve exact outputs and sampled combined memory, with all clinical metrics pending. See [the report](STAGE3B_RESULTS.md).

The 18-scenario fictional recording kit includes provisional Kannada reference drafts, expected facts, instructions, a blank permission record and a pending manifest for a possible 9 December session. No healthcare audio, consent, verified native transcript or clinical result has been fabricated. The user's follow-up explicitly keeps this evaluation pending rather than blocking engineering. Actual speaker/device microphone acceptance is also pending; recorder behavior is exercised with explicit device doubles and file-based browser flows use real licensed speech.

The original plan's ASR stage is partially integrated for Kannada only; the two-way speech/UI cascade and TTS stages are incomplete. Do not begin Hindi ASR, TTS, new model acquisition or unrelated frameworks without another instruction.
