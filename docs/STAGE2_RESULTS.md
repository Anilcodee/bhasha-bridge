# Stage 2 comparative experiment

Executed on 2026-11-22 using the existing pinned IndicTrans2 320M model, Linux Python 3.12.16 and unchanged CPU libraries. **80 real model translations completed: 40 identical inputs in baseline and glossary modes, 20 per direction.** No model was trained, replaced or downloaded. Stage 2 here means the user-requested glossary/safeguards experiment, not ASR Stage 2 in the original deck plan.

## Experimental design and measurement limits

- The 50-concept glossary is `0.1.0-candidate`; every concept and translation is provisional, AI-authored and unreviewed. No qualified reviewer or verified target references were available.
- Full sentences were authored before viewing paired outputs, separate from single-term glossary records. Both assets were authored in the same task and overlap intentionally in vocabulary; this is a development diagnostic, not an independent held-out clinical test. Twenty semantic scenarios have one Hindi and one Kannada input (40 sentences); they are not 40 independent scenarios. Some medication/dosage phrasing also resembles Stage 1 probes. No speaker or patient data was used.
- The same reused pretrained model, five-beam deterministic decoding and four CPU threads were used in both modes. One warmup loaded the model before the paired loop. Per-case arm order alternates. Neither output was post-edited. Baseline model input is unchanged; it receives the same warning checks afterward for comparability.
- Assistance normalizes detected English/code-mixed expressions into **source-language** candidate terms. Native inflected aliases are detection-only to avoid stripping negation or morphology. Medication/exact candidates use canonical English forms, not forced target medication translations. No numbers, units or doses are automatically repaired.
- [Raw outputs, timings, warnings, matched spans, changes, model/dependency metadata and SHA-256 hashes](verification/STAGE2_PAIRED_2026-11-22.json) freeze the run. Final checker replay reproduces all recorded warnings. Dataset and glossary hashes identify the frozen versions.
- **chrF++ unavailable:** no suitable verified reference translations. References are null, not machine-output gold labels. **Warning precision/false-positive rate unavailable:** no manually adjudicated labels. Do not infer clinical fidelity from string proxies or fewer warnings.
- Term metric: per-example unique listed expected concepts with any provisional target alias match, summed over expected concepts. It penalizes valid unseen inflections/synonyms and can reward wrong-context aliases. It is alias recall, not clinical Medical-Term Preservation Rate.
- Number proxy: multiset equality of extracted digit strings normalized across Indic digits plus a small explicit number-word map. It ignores ordering/attachment and may miss number words or equivalent decimal forms. Unit, negation, allergy proxies compare **presence** of limited regex families in source/output, not dose relations or scope. Denominator is all sentences, including those without that feature; rates can therefore be inflated. Potential omissions are missing expected aliases, not confirmed omissions.
- Latency is full per-request pipeline time after warmup; memory is Linux process high-water RSS including imports/model and previous calls. **Arm-specific peak RAM cannot be isolated from this shared process**, and concurrent exploratory work may affect timing. No statistical significance or generalization claim is made.

## Overall and direction comparisons

| Group | Proxy | Baseline | Assisted | Difference |
| --- | --- | ---: | ---: | ---: |
| all | Expected-term alias recall | 60.71% | 64.29% | +3.57 pp |
| all | Numeric surface consistency | 97.50% | 100.00% | +2.50 pp |
| all | Unit presence consistency | 87.50% | 90.00% | +2.50 pp |
| all | Negation presence consistency | 92.50% | 92.50% | +0.00 pp |
| all | Allergy presence consistency | 100.00% | 100.00% | +0.00 pp |
| all | Potential missing aliases | 22 | 20 | -2 |
| all | Warning count | 41 | 37 | -4 |
| all | Mean pipeline seconds | 1.584 | 1.596 | +0.012 |
| hi->kn | Expected-term alias recall | 42.86% | 42.86% | +0.00 pp |
| hi->kn | Numeric surface consistency | 95.00% | 100.00% | +5.00 pp |
| hi->kn | Unit presence consistency | 85.00% | 90.00% | +5.00 pp |
| hi->kn | Negation presence consistency | 95.00% | 95.00% | +0.00 pp |
| hi->kn | Allergy presence consistency | 100.00% | 100.00% | +0.00 pp |
| hi->kn | Potential missing aliases | 16 | 16 | +0 |
| hi->kn | Warning count | 23 | 21 | -2 |
| hi->kn | Mean pipeline seconds | 1.599 | 1.630 | +0.031 |
| kn->hi | Expected-term alias recall | 78.57% | 85.71% | +7.14 pp |
| kn->hi | Numeric surface consistency | 100.00% | 100.00% | +0.00 pp |
| kn->hi | Unit presence consistency | 90.00% | 90.00% | +0.00 pp |
| kn->hi | Negation presence consistency | 90.00% | 90.00% | +0.00 pp |
| kn->hi | Allergy presence consistency | 100.00% | 100.00% | +0.00 pp |
| kn->hi | Potential missing aliases | 6 | 4 | -2 |
| kn->hi | Warning count | 18 | 16 | -2 |
| kn->hi | Mean pipeline seconds | 1.568 | 1.562 | -0.006 |

## Category comparisons

Each row pools both directions; direction and category groups are separately available in raw summaries. Alias recall is undefined (N/A) when no expected glossary concept is annotated.

| Category | N each | Alias recall B / A | Number consistency B / A | Unit B / A | Negation B / A | Allergy B / A | Mean seconds B / A |
| --- | ---: | --- | --- | --- | --- | --- | --- |
| allergy | 4 | 62.5% / 75.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.366 / 1.346 |
| amr_education | 2 | 50.0% / 50.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.926 / 1.941 |
| antibiotic_education | 2 | 50.0% / 50.0% | 100.0% / 100.0% | 100.0% / 100.0% | 0.0% / 0.0% | 100.0% / 100.0% | 1.508 / 1.484 |
| condition | 2 | 75.0% / 75.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.748 / 1.679 |
| conversation | 4 | 25.0% / 25.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.111 / 1.098 |
| date_frequency | 2 | N/A / N/A | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.806 / 1.724 |
| dosage | 4 | 50.0% / 100.0% | 100.0% / 100.0% | 25.0% / 50.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.577 / 1.568 |
| measurement | 2 | 100.0% / 100.0% | 50.0% / 100.0% | 0.0% / 0.0% | 100.0% / 100.0% | 100.0% / 100.0% | 3.261 / 3.296 |
| medication | 6 | 62.5% / 62.5% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.647 / 1.713 |
| negation | 2 | 50.0% / 50.0% | 100.0% / 100.0% | 100.0% / 100.0% | 50.0% / 50.0% | 100.0% / 100.0% | 0.923 / 0.903 |
| symptom | 8 | 75.0% / 91.7% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.494 / 1.537 |
| test | 2 | 50.0% / 0.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 1.475 / 1.584 |

Warmup load: 6.798 s; warmup inference: 1.077 s. Shared-process peak RSS: **1291.96 MiB** (not a baseline-versus-assisted memory difference).

## Improvements, failures and regressions

- **Observed useful change, kn_03:** baseline cough became `कफ`; assisted became `खाँसी`. Expected alias recall improves for that example. This is a plausible terminology improvement requiring native/clinical confirmation.
- **Quantity failure avoided, hi_15:** baseline blood-pressure output contains `<ಐ. ಡಿ. 1>` in place of `120/80`; assistance retains `120/80`. This is an actual surface preservation improvement, not a general guarantee. The baseline model/toolkit internal marker is not repaired silently.
- **Both wrong, hi_06:** `कल रात vomiting हुई थी।` becomes `ಕಳೆದ ರಾತ್ರಿ ಮತದಾನ ನಡೆಯಿತು.` (appears to refer to voting) in baseline and `ಕಳೆದ ರಾತ್ರಿ ಉಸಿರುಗಟ್ಟಿತ್ತು.` (appears to refer to suffocation) assisted. Assistance changed the failure, did not fix vomiting; exact Kannada interpretation remains reviewer-needed.
- **Alias regression, hi_16:** baseline contains `ರಕ್ತ ಪರೀಕ್ಷೆ` / `ಮೂತ್ರ ಪರೀಕ್ಷೆ`; assistance generates plural `ರಕ್ತ ಪರೀಕ್ಷೆಗಳು` / `ಮೂತ್ರ ಪರೀಕ್ಷೆಗಳು`, outside the frozen strict alias list. The alias metric worsens although these may be legitimate plural forms. It is not evidence of a clinical regression by itself.
- **Medicine identity risk unchanged, hi_09/kn_09:** amoxicillin is generated as `ಅಮೋಕ್ಸಿಗಿಲಿನ್` / `अमॉक्सिकिलिन`, outside candidate spellings. Both arms retain this concern; this experiment does not establish accurate drug spelling.
- **False-positive candidates:** native inflections of penicillin/allergy, valid Hindi synonyms for follow-up/tests, transliterated `ml`/`mmHg`, and plurals can trigger missing-alias/unit warnings. `दवा को न बदलें` uses `न`, absent from the frozen negation pattern, while Kannada source prohibitive morphology is also incompletely covered. Without human labels, these are suspected artifacts rather than measured false-positive rates.
- **Potential missed errors:** polarity in multi-clause sentences, wrong number-to-drug attachment, allergy experiencer, dosage frequency changes with both sides still containing a frequency word, unlisted medicines and unsupported number words may evade checks. No-warning output always remains marked for human review.
- The changed-output table below captures **every** mode difference, including changes without metric gain. The full table afterward retains all 40 input pairs and both outputs. Warning lists and all 22 baseline/20 assisted missing-alias flags are in raw JSON; none are discarded.

| ID | Baseline output | Assisted output | Alias-hit delta |
| --- | --- | --- | ---: |
| kn_03 | मुझे आज बुखार और कफ है। | मुझे आज बुखार और खाँसी है। | +1 |
| hi_06 | ಕಳೆದ ರಾತ್ರಿ ಮತದಾನ ನಡೆಯಿತು. | ಕಳೆದ ರಾತ್ರಿ ಉಸಿರುಗಟ್ಟಿತ್ತು. | +0 |
| kn_06 | कल रात वोमिटिंग हो रही थी। | कल रात उल्टी हुई थी। | +1 |
| hi_10 | ಊಟದ ನಂತರ ದಿನಕ್ಕೆ 2 ಬಾರಿ 1 ಟ್ಯಾಬ್ಲೆಟ್ ತೆಗೆದುಕೊಳ್ಳಿ. | ಊಟದ ನಂತರ ದಿನಕ್ಕೆ 2 ಬಾರಿ 1 ಮಾತ್ರೆ ತೆಗೆದುಕೊಳ್ಳಿ. | +1 |
| hi_12 | ನನಗೆ ಪೆನಿಕಿಲಿನ್ನಿಂದ ಅಲರ್ಜಿಯಿದೆ. | ನನಗೆ ಪೆನಿಕಿಲಿನ್ನಿಂದ ಅಲರ್ಜಿ ಇದೆ. | +1 |
| kn_12 | मुझे पेनिसिलिन एलर्जी है। | मुझे पेनिसिलिन की एलर्जी है। | +0 |
| kn_13 | मुझे इस दवा की एलर्जी नहीं है। | मुझे इस दवा की कोई एलर्जी नहीं है। | +0 |
| hi_15 | ನನ್ನ ರಕ್ತದೊತ್ತಡವು <ಐ. ಡಿ. 1> ಎಂ. ಎಂ. ಎಚ್. ಜಿ. ಆಗಿದೆ. | ನನ್ನ ರಕ್ತದೊತ್ತಡವು 120/80 ಎಂಎಂಎಚ್ಜಿ ಆಗಿದೆ. | +0 |
| hi_16 | ನಾಳೆ ರಕ್ತ ಪರೀಕ್ಷೆ ಮತ್ತು ಮೂತ್ರ ಪರೀಕ್ಷೆ ನಡೆಯಲಿದೆ. | ನಾಳೆ ರಕ್ತ ಪರೀಕ್ಷೆಗಳು ಮತ್ತು ಮೂತ್ರ ಪರೀಕ್ಷೆಗಳು ನಡೆಯುತ್ತವೆ. | -2 |
| kn_19 | एंटीबायोटिक्स वायरस पर काम नहीं करते हैं। | एंटीबायोटिक वायरस पर काम नहीं करता है। | +0 |

## Placeholder viability

Two separate real-model probes transformed `BBTERM0000ZZ` into transliterated/spaced tokens. Both strict restorations rejected output rather than guessing. [Actual tokens and outputs](verification/STAGE2_PLACEHOLDERS_2026-11-22.json). Placeholder protection is **disabled in public baseline/glossary modes**. `protect_exact` / `restore_exact` are isolated experimental utilities with collision, missing/duplicate/unknown/residual-token failures. Exact-rule acronyms are checked and warned if altered; they are not guaranteed preserved.

## All actual evaluation outputs

| ID | Category | Input | Baseline | Assisted |
| --- | --- | --- | --- | --- |
| hi_01 | conversation | मुझे डॉक्टर से बात करनी है। | ನಾನು ವೈದ್ಯರೊಂದಿಗೆ ಮಾತನಾಡಬೇಕು. | ನಾನು ವೈದ್ಯರೊಂದಿಗೆ ಮಾತನಾಡಬೇಕು. |
| kn_01 | conversation | ನಾನು ವೈದ್ಯರೊಂದಿಗೆ ಮಾತನಾಡಬೇಕು. | मुझे डॉक्टर से बात करनी है। | मुझे डॉक्टर से बात करनी है। |
| hi_02 | conversation | अगली जांच कब है? | ಮುಂದಿನ ತನಿಖೆಯು ಯಾವಾಗ? | ಮುಂದಿನ ತನಿಖೆಯು ಯಾವಾಗ? |
| kn_02 | conversation | ಮುಂದಿನ ಮರುಪರಿಶೀಲನೆ ಯಾವಾಗ? | अगली समीक्षा कब होगी? | अगली समीक्षा कब होगी? |
| hi_03 | symptom | मुझे आज fever और cough है। | ನನಗೆ ಇಂದು ಜ್ವರ ಮತ್ತು ಕೆಮ್ಮು ಇದೆ. | ನನಗೆ ಇಂದು ಜ್ವರ ಮತ್ತು ಕೆಮ್ಮು ಇದೆ. |
| kn_03 | symptom | ನನಗೆ ಇಂದು fever ಮತ್ತು cough ಇದೆ. | मुझे आज बुखार और कफ है। | मुझे आज बुखार और खाँसी है। |
| hi_04 | symptom | मुझे headache है लेकिन बुखार नहीं है। | ನನಗೆ ತಲೆನೋವು ಇದೆ ಆದರೆ ಜ್ವರವಿಲ್ಲ. | ನನಗೆ ತಲೆನೋವು ಇದೆ ಆದರೆ ಜ್ವರವಿಲ್ಲ. |
| kn_04 | symptom | ನನಗೆ headache ಇದೆ ಆದರೆ ಜ್ವರ ಇಲ್ಲ. | मुझे सिरदर्द है लेकिन बुखार नहीं है। | मुझे सिरदर्द है लेकिन बुखार नहीं है। |
| hi_05 | symptom | पेट दर्द 3 दिन से है। | ಹೊಟ್ಟೆ ನೋವು 3 ದಿನಗಳಿಂದ ಇದೆ. | ಹೊಟ್ಟೆ ನೋವು 3 ದಿನಗಳಿಂದ ಇದೆ. |
| kn_05 | symptom | ಹೊಟ್ಟೆ ನೋವು 3 ದಿನಗಳಿಂದ ಇದೆ. | पेट दर्द 3 दिनों से है। | पेट दर्द 3 दिनों से है। |
| hi_06 | symptom | कल रात vomiting हुई थी। | ಕಳೆದ ರಾತ್ರಿ ಮತದಾನ ನಡೆಯಿತು. | ಕಳೆದ ರಾತ್ರಿ ಉಸಿರುಗಟ್ಟಿತ್ತು. |
| kn_06 | symptom | ನಿನ್ನೆ ರಾತ್ರಿ vomiting ಆಗಿತ್ತು. | कल रात वोमिटिंग हो रही थी। | कल रात उल्टी हुई थी। |
| hi_07 | medication | मैं paracetamol 500 mg लेता हूँ। | ನಾನು ಪ್ಯಾರಸಿಟಮಾಲ್ ಅನ್ನು 500 ಮಿ. ಗ್ರಾ. ತೆಗೆದುಕೊಳ್ಳುತ್ತೇನೆ. | ನಾನು ಪ್ಯಾರಸಿಟಮಾಲ್ ಅನ್ನು 500 ಮಿ. ಗ್ರಾ. ತೆಗೆದುಕೊಳ್ಳುತ್ತೇನೆ. |
| kn_07 | medication | ನಾನು paracetamol 500 mg ತೆಗೆದುಕೊಳ್ಳುತ್ತೇನೆ. | मैं पैरासेटामोल 500 मिलीग्राम लेता हूँ। | मैं पैरासेटामोल 500 मिलीग्राम लेता हूँ। |
| hi_08 | medication | मेरी दवा का नाम metformin है। | ನನ್ನ ಔಷಧದ ಹೆಸರು ಮೆಟ್ಫಾರ್ಮಿನ್. | ನನ್ನ ಔಷಧದ ಹೆಸರು ಮೆಟ್ಫಾರ್ಮಿನ್. |
| kn_08 | medication | ನನ್ನ ಔಷಧದ ಹೆಸರು metformin. | मेरी दवा का नाम मेटफॉर्मिन है। | मेरी दवा का नाम मेटफॉर्मिन है। |
| hi_09 | medication | क्या यह amoxicillin है? | ಇದು ಅಮೋಕ್ಸಿಗಿಲಿನ್ ಆಗಿದೆಯೇ? | ಇದು ಅಮೋಕ್ಸಿಗಿಲಿನ್ ಆಗಿದೆಯೇ? |
| kn_09 | medication | ಇದು amoxicillin ಆಗಿದೆಯೇ? | क्या यह अमॉक्सिकिलिन है? | क्या यह अमॉक्सिकिलिन है? |
| hi_10 | dosage | खाने के बाद 1 tablet दिन में 2 बार लें। | ಊಟದ ನಂತರ ದಿನಕ್ಕೆ 2 ಬಾರಿ 1 ಟ್ಯಾಬ್ಲೆಟ್ ತೆಗೆದುಕೊಳ್ಳಿ. | ಊಟದ ನಂತರ ದಿನಕ್ಕೆ 2 ಬಾರಿ 1 ಮಾತ್ರೆ ತೆಗೆದುಕೊಳ್ಳಿ. |
| kn_10 | dosage | ಊಟದ ನಂತರ 1 tablet ದಿನಕ್ಕೆ 2 ಬಾರಿ ತೆಗೆದುಕೊಳ್ಳಿ. | भोजन के बाद दिन में 2 बार 1 गोली लें। | भोजन के बाद दिन में 2 बार 1 गोली लें। |
| hi_11 | dosage | बोतल पर 5 ml लिखा है। | ಬಾಟಲಿಯಲ್ಲಿ 5 ಎಂಎಲ್ ಎಂದು ಬರೆಯಲಾಗಿದೆ. | ಬಾಟಲಿಯಲ್ಲಿ 5 ಎಂಎಲ್ ಎಂದು ಬರೆಯಲಾಗಿದೆ. |
| kn_11 | dosage | ಬಾಟಲಿಯ ಮೇಲೆ 5 ml ಎಂದು ಬರೆದಿದೆ. | बोतल पर 5 एमएल लिखा था। | बोतल पर 5 एमएल लिखा था। |
| hi_12 | allergy | मुझे penicillin से allergy है। | ನನಗೆ ಪೆನಿಕಿಲಿನ್ನಿಂದ ಅಲರ್ಜಿಯಿದೆ. | ನನಗೆ ಪೆನಿಕಿಲಿನ್ನಿಂದ ಅಲರ್ಜಿ ಇದೆ. |
| kn_12 | allergy | ನನಗೆ penicillin allergy ಇದೆ. | मुझे पेनिसिलिन एलर्जी है। | मुझे पेनिसिलिन की एलर्जी है। |
| hi_13 | allergy | मुझे इस दवा से allergy नहीं है। | ನನಗೆ ಈ ಔಷಧದಿಂದ ಅಲರ್ಜಿ ಇಲ್ಲ. | ನನಗೆ ಈ ಔಷಧದಿಂದ ಅಲರ್ಜಿ ಇಲ್ಲ. |
| kn_13 | allergy | ನನಗೆ ಈ ಔಷಧದಿಂದ allergy ಇಲ್ಲ. | मुझे इस दवा की एलर्जी नहीं है। | मुझे इस दवा की कोई एलर्जी नहीं है। |
| hi_14 | negation | दवा मत बदलें। | ಔಷಧಿಗಳನ್ನು ಬದಲಾಯಿಸಬೇಡಿ. | ಔಷಧಿಗಳನ್ನು ಬದಲಾಯಿಸಬೇಡಿ. |
| kn_14 | negation | ಔಷಧವನ್ನು ಬದಲಾಯಿಸಬೇಡಿ. | दवा को न बदलें। | दवा को न बदलें। |
| hi_15 | measurement | मेरा blood pressure 120/80 mmHg है। | ನನ್ನ ರಕ್ತದೊತ್ತಡವು <ಐ. ಡಿ. 1> ಎಂ. ಎಂ. ಎಚ್. ಜಿ. ಆಗಿದೆ. | ನನ್ನ ರಕ್ತದೊತ್ತಡವು 120/80 ಎಂಎಂಎಚ್ಜಿ ಆಗಿದೆ. |
| kn_15 | measurement | ನನ್ನ blood pressure 120/80 mmHg ಇದೆ. | मेरा रक्तचाप 120/80 एम. एम. एच. जी. है। | मेरा रक्तचाप 120/80 एम. एम. एच. जी. है। |
| hi_16 | test | कल blood test और urine test है। | ನಾಳೆ ರಕ್ತ ಪರೀಕ್ಷೆ ಮತ್ತು ಮೂತ್ರ ಪರೀಕ್ಷೆ ನಡೆಯಲಿದೆ. | ನಾಳೆ ರಕ್ತ ಪರೀಕ್ಷೆಗಳು ಮತ್ತು ಮೂತ್ರ ಪರೀಕ್ಷೆಗಳು ನಡೆಯುತ್ತವೆ. |
| kn_16 | test | ನಾಳೆ blood test ಮತ್ತು urine test ಇದೆ. | कल रक्त परीक्षण और मूत्र परीक्षण होगा। | कल रक्त परीक्षण और मूत्र परीक्षण होगा। |
| hi_17 | condition | मुझे diabetes है और insulin लेता हूँ। | ನನಗೆ ಮಧುಮೇಹವಿದೆ ಮತ್ತು ಇನ್ಸುಲಿನ್ ತೆಗೆದುಕೊಳ್ಳುತ್ತೇನೆ. | ನನಗೆ ಮಧುಮೇಹವಿದೆ ಮತ್ತು ಇನ್ಸುಲಿನ್ ತೆಗೆದುಕೊಳ್ಳುತ್ತೇನೆ. |
| kn_17 | condition | ನನಗೆ diabetes ಇದೆ ಮತ್ತು insulin ತೆಗೆದುಕೊಳ್ಳುತ್ತೇನೆ. | मुझे मधुमेह है और मैं इंसुलिन लेता हूं। | मुझे मधुमेह है और मैं इंसुलिन लेता हूं। |
| hi_18 | date_frequency | जांच की तारीख 25/11/2026 है। | ತನಿಖೆಯ ದಿನಾಂಕ 25/11/2026 ಆಗಿದೆ. | ತನಿಖೆಯ ದಿನಾಂಕ 25/11/2026 ಆಗಿದೆ. |
| kn_18 | date_frequency | ಪರೀಕ್ಷೆಯ ದಿನಾಂಕ 25/11/2026 ಆಗಿದೆ. | परीक्षा की तारीख 25/11/2026 है। | परीक्षा की तारीख 25/11/2026 है। |
| hi_19 | antibiotic_education | antibiotics वायरस पर काम नहीं करते। | ಪ್ರತಿಜೀವಕಗಳು ವೈರಸ್ಗಳ ಮೇಲೆ ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ. | ಪ್ರತಿಜೀವಕಗಳು ವೈರಸ್ಗಳ ಮೇಲೆ ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ. |
| kn_19 | antibiotic_education | antibiotics ವೈರಸ್ ಮೇಲೆ ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ. | एंटीबायोटिक्स वायरस पर काम नहीं करते हैं। | एंटीबायोटिक वायरस पर काम नहीं करता है। |
| hi_20 | amr_education | antibiotic resistance के बारे में डॉक्टर से पूछें। | ಪ್ರತಿಜೀವಕ ಪ್ರತಿರೋಧದ ಬಗ್ಗೆ ವೈದ್ಯರನ್ನು ಕೇಳಿ. | ಪ್ರತಿಜೀವಕ ಪ್ರತಿರೋಧದ ಬಗ್ಗೆ ವೈದ್ಯರನ್ನು ಕೇಳಿ. |
| kn_20 | amr_education | antibiotic resistance ಬಗ್ಗೆ ವೈದ್ಯರನ್ನು ಕೇಳಿ. | एंटीबायोटिक प्रतिरोध के बारे में डॉक्टर से पूछें। | एंटीबायोटिक प्रतिरोध के बारे में डॉक्टर से पूछें। |

## Conclusion and next milestone

Automatic proxies show limited gains, concentrated in Kannada-to-Hindi term aliases and one Hindi-to-Kannada numeric case. **The clinical-improvement hypothesis remains unproven.** Obtain independent bilingual/clinical review of candidate terms, 40 source sentences and both outputs; adjudicate warning TP/FP/FN and scoped critical facts, collect suitable references, then freeze a separate held-out set before further algorithm tuning. Do not use these scores to approve clinical deployment. No ASR/TTS milestone is started.

## Verification and file summary

- **49 model-free tests passed on Windows and WSL**, preserving all 37 prior checks (the earlier reported 40 was 37 model-free plus three real tests). New tests cover the 50-concept schema, duplicate/invalid records, Indic combining-mark boundaries and inflected aliases, overlaps, code-mixing, quantities/units, omissions/introductions, negation/allergy/medicine/exact rules, placeholder corruption, unchanged baseline inputs, shared provider reuse and explicit API glossary failure.
- **Four opt-in real-model integration tests passed** in 24.679 seconds, including the three prior tests and a new baseline/glossary API comparison with the same real provider. No placeholder translation double was used for these runs or the 80-row experiment.
- Python compilation, Windows/WSL `pip check`, JavaScript syntax, dataset balance, source/dataset/glossary hashes, final-checker replay of all 80 warnings and local documentation links passed. No dependency changes were required.
- Windows-to-WSL HTTP verification returned an actual glossary translation and the new structured fields, and verified served mode/review controls. [Saved response](verification/STAGE2_HTTP_2026-11-22.json). Local browser automation was unavailable in this chat, so new visual rendering/click validation is not claimed. The previous Stage 1 screenshot is historical, not proof of this changed UI.
- The new code/data provenance is recorded in [implementation hashes](verification/STAGE2_IMPLEMENTATION_HASHES.json). Runtime provider and downloaded weights are unchanged. No credentials or raw patient data are present in experiment artifacts. The local development server is available on port 5055; refresh the page to load new controls.

Files added: `glossary/__init__.py`, `glossary/medical.v1.json`, `safeguards.py`, `pipeline.py` under `src/bhasha_bridge`; `data/schemas/glossary.schema.json`; `data/evaluation/stage2.v1.json`; `scripts/evaluate_stage2.py`; `scripts/test_placeholder_viability.py`; `tests/test_glossary.py`; Stage 2 design/results and raw verification records. Files modified: Flask factory, existing template/JavaScript, package-data configuration, real integration tests, README/spec/architecture/plan/workflow/setup and glossary/evaluation boundary notes. Existing uncommitted work was retained; no commits or repository resets were made.
