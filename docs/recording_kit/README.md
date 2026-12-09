# Kannada fictional healthcare recording kit — planned 9 December 2026

Status: **18 draft scenarios; zero recordings; consent not yet obtained; all references unverified.** A speaker is expected on 9 December and may choose whether to participate. Availability is not consent. These AI-authored prompts must be checked by a Kannada speaker before use. They are translation research content, not real patient information or medication advice.

[Structured prompt/manifest template](../../data/recording_kit/kannada_healthcare.v1.pending.json) contains Kannada draft reference text, an English meaning aid, expected critical information and blank recording/review fields. [Printable prompt cards](PROMPTS.md) and [blank consent template](CONSENT_TEMPLATE.md). Do not treat these drafts as gold ASR references or verified Hindi translations.

## Before recording

1. Explain the project in a language the participant understands. Participation is voluntary; declining/skipping/stopping has no penalty. Use the institution's approved consent process where applicable. This template does not constitute ethics approval.
2. Agree on local storage, who can access recordings, deletion date and any classroom demonstration separately. No public release/cloud upload is assumed. Complete actual permission before activating the microphone. **This checkout is inside OneDrive: Git ignore does not prevent cloud synchronization.** Keep real consent/audio outside the checkout and any synchronized folder, for example `/home/aaditya24004/bhasha-private/healthcare-kn/` in the WSL Linux filesystem. Never put signed/identifying permission evidence in Git.
3. Use a pseudonymous speaker code such as `KN_S01`; keep any identity mapping with private consent evidence. Do not record a name, address, real medical history or identifying details in audio. Use an adult volunteer or the institution's required guardian-consent process for a minor participant.
4. Read each Kannada prompt together. Correct unnatural wording/spelling or the intended fictional meaning **before** recording; version the corrected prompt rather than overwriting this frozen draft. Retain English drug names/code-mixing where relevant. The English aid is also a draft, not expert adjudication.
5. Prefer a quiet room, constant microphone distance and natural Kannada speech. Each complete utterance should usually fit 5–10 seconds; maximum accepted length is 30 seconds. Avoid clipping/very low volume. Do not add a spoken filename or scenario number to the utterance.

## Record with the local application

1. Launch the Stage 3B application as described in [the Stage 3B guide](../STAGE3B_RESULTS.md). Open `http://127.0.0.1:5055/` in a current browser.
2. Choose **Fictional scenario, speaker consent obtained** only after actual agreement. Check the permission/no-patient-information box. Click **Record Kannada speech**, then allow the browser's microphone permission yourself. This records a complete turn, not streaming ASR.
3. Read one agreed prompt. Click **Stop recording**, preview it, and discard/re-record if truncated, clipped, silent or otherwise unusable.
4. The app does not save audio automatically, and releases its audio/preview after a processing attempt. **Save an agreed research take before clicking Transcribe:** explicitly click **Save WAV** and save/rename it to `kn_health_01_take1.wav` (and so on) in the agreed local folder outside cloud synchronization. Use Save As/check the browser download location. One suitable destination is the WSL folder `/home/aaditya24004/bhasha-private/healthcare-kn/audio/`, reachable from Windows as `\\wsl.localhost\Ubuntu\home\aaditya24004\bhasha-private\healthcare-kn\audio`. Create it privately before the session (commands below). Do not use this OneDrive checkout for real participant audio/consent. If only demonstrating without retention, discard after use.
5. Save one natural take for each scenario first. Optional second takes or noisy/code-mixed variations must have distinct filenames/metadata. Do not use the same speaker/takes as independent generalization evidence. Do not train/tune the model on this set.

## Produce references from actual recordings

For each saved WAV, listen to the actual audio and transcribe what was really said, including code-mixed words, numbers and negation. A reading prompt alone does not establish the spoken reference. Preserve any deviations; do not rewrite the reference to make ASR output look correct. Record a pseudonymous reviewer code/date and any disagreement. A bilingual reviewer must independently check clinical entities, quantity/unit relations, polarity and any Hindi reference translation. Keep participant identifiers outside the public manifest.

Copy the draft manifest to the private Linux `processed/collection.json` folder, add the actual paths and consent-record reference, and fill `verified_transcript` only after listening/review. Keep `verified_translation: null` until an actual bilingual review exists. Populate source/target language, clinical category, speaker region (coarse/nonidentifying), reference version and take ID. No clinical metric may be inferred from draft expected facts alone.

Prepare local storage from PowerShell before recording (these commands do not create audio, sign consent or mark references verified):

```powershell
wsl -d Ubuntu --exec bash -lc 'umask 077; mkdir -p /home/aaditya24004/bhasha-private/healthcare-kn/audio /home/aaditya24004/bhasha-private/healthcare-kn/consent /home/aaditya24004/bhasha-private/healthcare-kn/processed; cp -n /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/data/recording_kit/kannada_healthcare.v1.pending.json /home/aaditya24004/bhasha-private/healthcare-kn/processed/collection.json'
```

For the existing ASR evaluator, prepare a separate list in the [ASR manifest schema](../../data/schemas/asr_manifest.schema.json): each row needs unique `id`, `language: kn`, actual `wav`, actual reviewed `reference`, `reference_status: verified`, provenance and private consent-record reference (not a participant name/signature). Add SHA-256 for the actual prepared WAV. Do not mark the current pending template as verified simply to satisfy validation.

Evaluation remains pending until those artifacts exist. Report ASR WER/CER with the existing normalization; compare baseline and glossary outputs on identical inputs. Explicitly reviewed critical-fact annotations are required before reporting critical-term, numeric or negation retention. Keep original ASR text distinct from corrected/confirmed input and record the correction provenance. User UI confirmation is not a professional clinical reference.

## Coverage

18 prompts cover symptom/duration and vomiting, positive/negative symptom combinations, allergy presence/absence, penicillin/paracetamol/amoxicillin/metformin/insulin names, number/unit and time relations, a fictional date, BP ordering and English code-switching. None instructs the participant to take medication or act on a dosage. Prompts about quantities refer to fictional written examples.
