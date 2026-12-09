# Stage 2.5 translation error analysis and evaluation readiness

Implemented on 2026-11-22. This milestone reuses the **recorded** Stage 2 translations; no model inference, new translation outputs, downloads, fine-tuning or reference generation were needed. The frozen 40-case dataset, 80 raw outputs, glossary and historical metric report are unchanged. All 40 review cases and both mode assessments remain **unreviewed**, with all rating/note/reviewer fields blank.

## Review artifacts and reproducibility

- [UTF-8 review CSV](review/stage25/translation_review.csv): one row per source case, both actual translations, expected critical information, source matches, original warnings, assistance changes and current replayed warnings. Separate baseline/glossary ratings avoid conflating a mode difference with an improvement.
- [Machine summary and warning replay](review/stage25/analysis_summary.json): frozen input hashes, case/direction counts, changed IDs and original-versus-current warning codes. No clinical accuracy, warning precision or reviewer judgments are calculated.
- [Reviewer guide](REVIEW_GUIDE.md): assessment procedure, field definitions, severity/error taxonomy and adjudication instructions.
- `scripts/prepare_stage25_review.py` uses `evaluation/review.py`; it verifies dataset/glossary hashes, complete unique mode pairs and exact source/direction consistency before exporting. UTF-8 BOM supports Hindi/Kannada on Windows. Serialized JSON cells preserve spans and commas safely. Existing review exports are never overwritten; use a new directory for a repeat run. No spreadsheet formulas or machine-authored human scores are present.

There are **40 cases**, **80 actual recorded outputs**, **10 cases with different assisted output**, and **0 human-reviewed cases**. Direction counts: 20 Hindi->Kannada, 20 Kannada->Hindi. Remaining 30 cases have exactly identical output strings. This says nothing about correctness.

## Every changed-output case

| ID | Source | Baseline | Assisted |
| --- | --- | --- | --- |
| kn_03 | ನನಗೆ ಇಂದು fever ಮತ್ತು cough ಇದೆ. | मुझे आज बुखार और कफ है। | मुझे आज बुखार और खाँसी है। |
| hi_06 | कल रात vomiting हुई थी। | ಕಳೆದ ರಾತ್ರಿ ಮತದಾನ ನಡೆಯಿತು. | ಕಳೆದ ರಾತ್ರಿ ಉಸಿರುಗಟ್ಟಿತ್ತು. |
| kn_06 | ನಿನ್ನೆ ರಾತ್ರಿ vomiting ಆಗಿತ್ತು. | कल रात वोमिटिंग हो रही थी। | कल रात उल्टी हुई थी। |
| hi_10 | खाने के बाद 1 tablet दिन में 2 बार लें। | ಊಟದ ನಂತರ ದಿನಕ್ಕೆ 2 ಬಾರಿ 1 ಟ್ಯಾಬ್ಲೆಟ್ ತೆಗೆದುಕೊಳ್ಳಿ. | ಊಟದ ನಂತರ ದಿನಕ್ಕೆ 2 ಬಾರಿ 1 ಮಾತ್ರೆ ತೆಗೆದುಕೊಳ್ಳಿ. |
| hi_12 | मुझे penicillin से allergy है। | ನನಗೆ ಪೆನಿಕಿಲಿನ್ನಿಂದ ಅಲರ್ಜಿಯಿದೆ. | ನನಗೆ ಪೆನಿಕಿಲಿನ್ನಿಂದ ಅಲರ್ಜಿ ಇದೆ. |
| kn_12 | ನನಗೆ penicillin allergy ಇದೆ. | मुझे पेनिसिलिन एलर्जी है। | मुझे पेनिसिलिन की एलर्जी है। |
| kn_13 | ನನಗೆ ಈ ಔಷಧದಿಂದ allergy ಇಲ್ಲ. | मुझे इस दवा की एलर्जी नहीं है। | मुझे इस दवा की कोई एलर्जी नहीं है। |
| hi_15 | मेरा blood pressure 120/80 mmHg है। | ನನ್ನ ರಕ್ತದೊತ್ತಡವು <ಐ. ಡಿ. 1> ಎಂ. ಎಂ. ಎಚ್. ಜಿ. ಆಗಿದೆ. | ನನ್ನ ರಕ್ತದೊತ್ತಡವು 120/80 ಎಂಎಂಎಚ್ಜಿ ಆಗಿದೆ. |
| hi_16 | कल blood test और urine test है। | ನಾಳೆ ರಕ್ತ ಪರೀಕ್ಷೆ ಮತ್ತು ಮೂತ್ರ ಪರೀಕ್ಷೆ ನಡೆಯಲಿದೆ. | ನಾಳೆ ರಕ್ತ ಪರೀಕ್ಷೆಗಳು ಮತ್ತು ಮೂತ್ರ ಪರೀಕ್ಷೆಗಳು ನಡೆಯುತ್ತವೆ. |
| kn_19 | antibiotics ವೈರಸ್ ಮೇಲೆ ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ. | एंटीबायोटिक्स वायरस पर काम नहीं करते हैं। | एंटीबायोटिक वायरस पर काम नहीं करता है। |

## Vomiting error: evidence, interpretation and unresolved cause

- `hi_06` source: `कल रात vomiting हुई थी।` Baseline: `ಕಳೆದ ರಾತ್ರಿ ಮತದಾನ ನಡೆಯಿತು.` Assisted: `ಕಳೆದ ರಾತ್ರಿ ಉಸಿರುಗಟ್ಟಿತ್ತು.` These are the exact recorded model outputs, not corrected translations.
- The earlier provisional reading of these Kannada phrases suggests voting in baseline and suffocation/choking in assistance. A bilingual reviewer must validate the meanings and severity. Both target strings omit the frozen vomiting aliases; the original checker already issues `concept_mismatch` for vomiting in **both** modes. Added marker checks do not solve semantic substitution.
- Assistance changed the source `vomiting` to candidate Hindi `उल्टी` before invoking the same model. The observed failure survives this source normalization. Without intermediate model-state analysis or a controlled new inference experiment, the cause cannot be assigned confidently to ambiguity, tokenizer behavior, model data or decoding. No root-cause claim or automatic correction is made.
- `kn_06` gives Hindi `कल रात वोमिटिंग हो रही थी।` in baseline and `कल रात उल्टी हुई थी।` assisted. The baseline transliteration is absent from the frozen aliases and warns; this may be an alias-coverage artifact rather than a missing symptom. Human judgments remain blank for both modes.
- The regression test verifies only that both saved `hi_06` outputs remain unchanged and retain a vomiting warning. It does not assert an invented gold translation, clinical severity or correct Kannada meaning.

## Other observed failures and proxy limitations

- `hi_15`: baseline replaced `120/80` with `<ಐ. ಡಿ. 1>`. The existing numeric checker flags the lost values. The new `unresolved_marker` warning points directly to the generated marker and never guesses a restoration. Assisted `120/80` remains unchanged. This is a verified surface artifact, not a diagnosis of the model internals.
- `hi_09` / `kn_09`: both modes produce amoxicillin spellings outside the candidate aliases (`ಅಮೋಕ್ಸಿಗಿಲಿನ್` / `अमॉक्सिकिलिन`). Medication mismatch warnings persist. Do not auto-correct drug names based on string similarity; reviewer must distinguish acceptable spelling, identity error and incomplete candidate dictionary.
- `hi_16`: assistance generates plural test expressions outside the exact alias list. The alias metric can worsen even if the translation is linguistically acceptable. The glossary is frozen in this milestone to avoid tuning test examples into a claimed metric gain.
- `kn_14`: `दवा को न बदलें।` uses standalone Hindi `न`. The original regex omitted this form. The software fix recognizes it only at Unicode letter/mark boundaries, preventing false matches in `नाम` or inside other words.
- `hi_19` / `kn_19`: the Kannada form ending `ದಿಲ್ಲ` was absent from the frozen regex. Explicit coverage removes a surface-presence mismatch against Hindi `नहीं`. This is marker coverage, not verified polarity scope or clinical accuracy.
- Word-number matching formerly used Python `\w` boundaries, which exclude combining marks. It could extract `एक` inside `एकीकरण`. It now uses the existing Unicode letter/number/mark boundary predicate. This is a synthetic software regression, not an expert language judgment.
- A new `negation_count_mismatch` warns when both sides have negation markers but the marker counts differ. It has **no hits in the current 80 recorded outputs**. Controlled software tests demonstrate its behavior only. Equivalent phrasing can use different marker counts, and equal counts do not prove aligned scope.
- Generic angle-bracket/protection-like output warns as a possible unresolved marker. Legitimate literal angle-bracket text can also trigger review. No automatic deletion/replacement occurs.

## Warning replay, not a new translation experiment

Checker version is `2.5.0`. Original warnings remain in their own CSV fields; replayed warnings are separate. Stage 2 headline metrics remain historical and are not overwritten by these warning changes.

| Mode | Original warnings | Replayed warnings | Difference |
| --- | ---: | ---: | ---: |
| baseline | 41 | 39 | -2 |
| glossary | 37 | 34 | -3 |

| Case/mode | Added codes | Removed codes |
| --- | --- | --- |
| kn_14 / baseline | none | negation_mismatch |
| kn_14 / glossary | none | negation_mismatch |
| hi_15 / baseline | unresolved_marker | none |
| hi_19 / baseline | none | negation_mismatch |
| hi_19 / glossary | none | negation_mismatch |
| kn_19 / baseline | none | negation_mismatch |
| kn_19 / glossary | none | negation_mismatch |

Fewer warnings do **not** establish better precision or safety. No TP/FP/FN labels exist yet. All warnings remain heuristic; no clinical score/reference is fabricated. The replay includes the same known data used to identify coverage gaps, so it is development evidence and not held-out validation.

## Reproduce without weights or credentials

From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_stage25_review.py --output-dir tmp/stage25-review-repeat
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q src tests scripts
.\.venv\Scripts\python.exe -m pip check
```

Choose a fresh output directory for every export. Copy the supplied CSV to a working review filename and preserve its immutable fields. Do not rerun a generator over reviewer annotations. The exporter uses the packaged current checker without importing torch, downloading weights or generating translations.

## Readiness decision

The review package and reproducible software analysis are ready. Clinical/linguistic evaluation is **not complete**: native source/reference verification, independent reviewers, severity adjudication, warning precision/recall and a new held-out set are outstanding. Finish source review and independently written references before calculating reference-based accuracy or chrF++. No ASR, TTS or model changes were made; IndicConformer work awaits the next user instruction.

## Verification and changed files

- **58 model-free tests passed in Windows and WSL**, including all 49 prior tests and nine Stage 2.5 regressions for preserved vomiting outputs/warnings, residual-marker spans, standalone Hindi negation/combining-mark boundaries, Kannada negation suffix coverage, count discrepancies, exact CSV round-trip/blank judgments/overwrite refusal and invalid evidence rejection.
- **Four existing real-model integration tests passed** in 25.694 seconds using the same offline checkpoint, including real CLI, both directions and both API modes. These were compatibility smoke checks only; no new 80-output experiment or historical score replacement occurred. Upstream SWIG deprecation warnings persist without test failure.
- Python compilation, Windows/WSL dependency checks, JavaScript syntax, local links, dataset/result hashes, CSV round-trip and summary counts were verified. No package installation or model download was performed.
- The existing local Flask process was identified by exact arguments, stopped once and restarted with the same launch helper so the new checker is active. Frontend source/design was not edited. HTTP verification confirms the preserved text interface and checker-version response; speech remains inactive.

Added: `src/bhasha_bridge/evaluation/review.py`, `scripts/prepare_stage25_review.py`, `tests/test_stage25.py`, the two review export artifacts, this analysis and `docs/REVIEW_GUIDE.md`. Changed runtime files: `safeguards.py` and the pipeline's checker-version metadata. Updated README/spec/architecture/plan/workflow. The model provider, checkpoint, glossary, raw Stage 2 dataset/results, original baseline CLI and Flask interface source were preserved. All pre-existing uncommitted work was retained.
