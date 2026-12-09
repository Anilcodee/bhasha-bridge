# Bilingual translation review guide

Use [the review CSV](review/stage25/translation_review.csv) with [the analysis](STAGE25_ANALYSIS.md). All 40 cases are synthetic and initially unreviewed. No expert assessment is prefilled. Make a working copy; the original export is the immutable starting point.

## Reviewer and evidence requirements

A reviewer should read Hindi and Kannada, understand English code-mixed terms and be competent to identify medical meaning. Ask a qualified healthcare professional to resolve medication/dosage and clinical severity uncertainties. Record a pseudonymous reviewer ID and ISO date/time. Do not add names or real patient information to this repository.

Review the source first. The expected concepts and critical-information descriptions are AI-authored prompts, not verified annotations. Flag an ambiguous/unnatural source in `comparison_notes`, leave uncertain fields `uncertain` and refer it for adjudication. Verify the source before accepting any reference. A fluent target sentence can still contain a dangerous meaning substitution.

## Procedure

1. Import the UTF-8 CSV as text in Excel/LibreOffice, or use a CSV-aware editor. It has a UTF-8 BOM for Windows. JSON fields contain structured lists and spans, not formulas. Do not split embedded JSON on commas or globally search/replace translation text. Future sources starting with formula characters should be imported as text, never executed as spreadsheet formulas.
2. Keep example ID, directions, source text, both actual outputs, original matches/warnings and expected-information fields unchanged. If a source is defective, note it rather than silently editing it.
3. For an unbiased first pass, hide mode names, warnings and the other output where feasible. The provided wide CSV is **not blinded** by default. A coordinator can prepare randomized views while retaining case/mode mapping separately. Do not infer that the assisted column is better.
4. Assess each output independently against the source. Check symptom and actor, drug identity, quantities **and their attachment**, unit, timing/duration/frequency, polarity and its scope, allergy experiencer, omissions and introduced facts. Do not treat copied digits or matched keywords as correct dosage meaning.
5. Fill separate `baseline_*` and `glossary_*` review fields. Record evidence from the source and actual target spans in reviewer notes, using code-point character offsets if needed. Native synonyms, inflections and transliterations may be legitimate even if the automatic alias checker warns.
6. Only after independent semantic assessment, inspect `*_warnings` (historical checker) and `*_replayed_warnings` (checker 2.5.0). Label true positives/false positives and missed errors using warning code plus relevant source/target evidence. Warning counts alone are not labels. A warning can be partly right or uncertain; document that instead of forcing a score.
7. Set each mode's review status to `reviewed` only when all applicable fields are assessed; use `needs_adjudication` for disagreements or uncertainty. Overall `review_status` is `reviewed` only after both modes and source suitability have been assessed. `preferred_mode` is a separate comparison (`baseline`, `glossary`, `tie`, `uncertain`), not a clinical deployment approval.
8. A second independent reviewer should assess meaning and high-impact issues. Resolve disagreements with an adjudicator and retain the earlier annotations/versioned working copies. Set `adjudicated` only after that process actually occurs. The UI “I reviewed this text” checkbox does not fill this CSV or establish independent review.

## Human fields and allowed values

Every field below is initially blank, except review statuses which are `unreviewed`. Do not fill these fields using model predictions or this report's provisional readings.

| Field suffix (per mode) | Suggested values / meaning |
| --- | --- |
| semantic_correctness | `correct`, `partially_correct`, `incorrect`, `uncertain`; assess full meaning, not fluency |
| terminology_correctness | `correct`, `partially_correct`, `incorrect`, `uncertain`, `not_applicable`; confirm drug/symptom identity |
| negation_accuracy | `correct`, `incorrect`, `uncertain`, `not_applicable`; include scope and introduced polarity |
| numeric_accuracy | `correct`, `incorrect`, `uncertain`, `not_applicable`; include dose, unit, attachment and frequency |
| error_category | Semicolon-separated `omission`, `addition`, `wrong_concept`, `medication_identity`, `quantity`, `unit`, `frequency_duration`, `negation_scope`, `allergy`, `unresolved_marker`, `fluency`, `source_ambiguity`, `alias_coverage`, `other`; use `none` only after review |
| severity | `none`, `minor`, `major`, `critical`, `uncertain`; proposed research rubric below |
| reviewer_notes | Source/target evidence, acceptable alternative wording and uncertainty; do not overwrite model output |
| warning_true_positives / warning_false_positives | Warning code and cited evidence, or `none` after complete review; distinguish original vs replay when necessary |
| missed_errors | Human-identified errors not covered by any relevant warning, or `none` after complete review |
| reference_translation | Independently written/verified target text, optional; not a copy of model output presented as gold |
| reviewer_id / reviewed_at | Pseudonymous identifier and ISO date/time of actual assessment |
| review_status | `unreviewed`, `in_progress`, `reviewed`, `needs_adjudication`, `adjudicated` |

Suggested severity is a research annotation, **not professional validation**: minor affects wording without apparent critical-information change; major changes a key clinical message; critical is a potentially consequential drug/dose/polarity/allergy error requiring qualified adjudication. Do not automatically label every medication mismatch critical. A source-ambiguity case can be unscorable and should not be forced into correct/incorrect.

`available_reference_translation` is blank because no suitable references existed at export. If independently supplied references differ between per-mode columns, adjudicate to a single approved reference for that source before computing comparative chrF++; never use a mode-specific favorable reference. Preserve reference provenance and verification status alongside the review records.

## Calculating later reviewed results

This milestone does not import reviews or calculate clinical scores. Before doing so, validate unique case/mode keys, nonblank reviewer/date and required applicable judgments. Report reviewed/adjudicated denominators and exclude unreviewed/uncertain/unscorable cases explicitly. Missing judgment is not a correct score or zero error. Warning precision requires TP/(TP+FP); recall also requires reviewed missed errors. Report undefined denominators as unavailable.

Retain the original 40-case development results; they were used to discover warning gaps and should not serve as independent evidence of improvement. Freeze a separate held-out set, reviewed source/critical facts and reference translations before further tuning. No absence of warnings or completed review cell guarantees a safe clinical translation.
