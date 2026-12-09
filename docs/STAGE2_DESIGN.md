# Stage 2 glossary and heuristic experiment

The user explicitly requested this glossary/safeguards/evaluation milestone on 2026-11-22. It advances text-only R03/R04/R08 work ahead of the deck's speech stages; it does not authorize ASR or TTS. The requested ~50 candidates are an initial subset of the deck's planned ~100 speaker-verified terms. **All 50 currently remain provisional.**

## Files and schema

- `src/bhasha_bridge/glossary/medical.v1.json`: versioned 50-concept trilingual candidate asset. English labels, Hindi/Kannada preferred forms, explicit native/English aliases, clinical categories, rule and provenance are supplied.
- `data/schemas/glossary.schema.json`: documented structural JSON Schema. The lightweight `Glossary` loader validates required fields, languages, aliases, enum values and unique IDs without adding a runtime dependency. Structure does not verify clinical correctness.
- `src/bhasha_bridge/glossary/__init__.py`: loader, Unicode matching, source normalization and isolated experimental protection/restoration utilities.
- `src/bhasha_bridge/pipeline.py`: single-provider baseline/glossary execution and structured warning orchestration.
- `src/bhasha_bridge/safeguards.py`: surface-level consistency checks; no output rewriting or clinical decisions.
- `data/evaluation/stage2.v1.json`: 40 synthetic source sentences, 20 in each direction, null references, expected concepts/critical-information descriptions and unreviewed status.
- `scripts/evaluate_stage2.py`, `scripts/test_placeholder_viability.py`: reproducible real-model experiment and separate placeholder diagnostic.
- `tests/test_glossary.py` and extended real integration test: schema/matching/checker/mode/error contracts with explicit doubles or opt-in actual weights.
- Existing Flask factory/API, template and JavaScript were extended with mode/warnings/review controls; model provider, checkpoint, dependencies and original CLI translation algorithm are unchanged.

Every candidate has `id`, `english`, `preferred.{hi,kn}`, `aliases.{en,hi,kn}`, `category`, `rule` (`translate`, `transliterate`, `exact`), `review_status`, `provenance` and `match_rule`. The current provenance says AI-authored candidate, no qualified validation. No external glossary is invented as a terminology source. Native preferred forms and aliases require independent review before any promotion. The CDC source in the evaluation data supports only the English antibiotic-education idea, not the multilingual wording: [CDC antibiotic use](https://www.cdc.gov/antibiotic-use/about/index.html).

## Assistance and matching policy

Matches use Python character offsets into the original Unicode string, case-insensitive literal aliases, and Unicode letter/number/mark boundaries. Combining marks are treated as part of words, avoiding unsafe Indic substrings. Longest spans win; remaining overlaps are rejected deterministically. Inflection support is **explicit aliases only**, not unrestricted stemming or substring suffix stripping. Canonically equivalent composed/decomposed Unicode variants are not fully normalized; unknown forms can be missed.

- **translate:** English/code-mixed aliases are normalized to the candidate preferred term in the **source** language, then passed to the unchanged model. This is experimental use of provisional terminology and is clearly labeled in the UI; it is not professional verification.
- **transliterate:** medication identity is canonicalized in English only where explicitly aliased; the pretrained model produces the target form. No unverified target medication spelling is forced. Missing medication/alias detection is a warning, not proof of wrong identity.
- **exact:** preserve the canonical English acronym in source preparation and warn if the source literal is absent in target. Exact preservation is a desired rule, **not guaranteed by generation**.

Native source forms, including explicitly recognized inflected/negative forms, are detection-only. They are not replaced as whole spans, preserving negation/morphology. Quantities, dosage units and timings are never silently corrected. Source changes are returned as `assistance_changes` with original spans. Both modes share `app.extensions['translator']`; no model clone, fine-tuning, second checkpoint or new AI dependency exists.

Placeholder source protection was explored with the actual checkpoint and failed in both probes: the model transliterated tokens. Strict restoration rejects collisions, lost/duplicate/corrupted/unknown tokens. **No placeholder path is enabled in the public modes.** Raw rejected outputs are recorded, not manually restored or presented as a valid translation.

## Safeguards and API

Both modes run the same checks on original source versus untouched model output. Warnings have `code`, `message`, `source_spans`, `target_spans` and `requires_human_review`. Spans contain character start/end and surface text where matched. Candidate concepts/medicine names are checked by alias sets; numbers by small multilingual surface extraction; unit/duration/frequency/negation/allergy by finite regex families. Newly introduced known concepts/values are flagged as well as potential omissions. Unknown concepts and scoped relationships remain unresolved. Exact-rule literal changes warn without repair.

`POST /api/translate` accepts optional `mode: baseline|glossary`; omitted mode retains baseline behavior. The response retains `translation`, `source`, `target`, `timing` and adds `mode`, `glossary_version`, `matched_terms`, `assistance_changes`, `warnings`, `requires_human_review: true`, `review_status: unreviewed` and `safety_notice`. Pipeline wall time is added separately from model load/inference time. Mode names never label output “clinically improved.”

A glossary failure in assisted mode returns **422 / glossary_failed**, with no translation and no silent baseline fallback. Users may explicitly select baseline. If warning assets fail in baseline mode, the original model output is still returned with a `safeguards_unavailable` warning. Unknown mode is 400. Existing input/provider/inference failure statuses and speech-disabled behavior remain intact.

The page retains its design and offers a mode selector, actual mode indication, warning list, matched provisional concepts and a checkbox: **“I reviewed this text”**. This is a local, non-persistent UI indicator, not a server attestation, clinical approval or TTS gate. Source/direction/mode edits invalidate it and clear old output. It stores no patient data. Speech confirmation/record/playback stay disabled.

No warnings never guarantees safety. The current checker does not prove medication-dose attachment, negation scope, temporal meaning, allergy experiencer or consistency for unseen words. Review remains required even after the checkbox is selected.

## Reproduce using existing WSL assets

No reinstall or checkpoint download is needed. Run from PowerShell:

```powershell
wsl -d Ubuntu --exec bash /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/run_wsl_text_server.sh
```

Use the existing server if already on port 5055. Open `http://127.0.0.1:5055/` and select the desired mode. If a server predates these changes, stop that specific server with Ctrl+C and restart once; the script intentionally has no reloader. Do not launch competing instances on the same port.

Re-run the paired experiment to an ignored new output file:

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-model/bin/python /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/evaluate_stage2.py --model-dir /home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582 --output /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tmp/stage2/repeated-comparison.json
```

Model-free tests, then real tests explicitly opted in:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q src tests scripts
.\.venv\Scripts\python.exe -m pip check
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model/bin/python -m unittest discover -s /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tests -v
wsl -d Ubuntu --exec env BHASHA_RUN_MODEL_INTEGRATION=1 BHASHA_TRUST_MODEL_CODE=1 BHASHA_MODEL_DIR=/home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-model/bin/python -m unittest discover -s /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tests/integration -v
```

Actual paired results and failures are in [STAGE2_RESULTS.md](STAGE2_RESULTS.md). The next milestone is independent native/clinical adjudication, gold references and a separately held-out test set—not speech integration or deployment.
