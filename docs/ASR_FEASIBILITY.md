# Stage 3A IndicConformer feasibility and historical approval gate

**2026-12-08 update: the user accepted Kannada access and explicitly approved the pinned 523.2 MB download. The approval checkpoint is cleared.** Real CPU CTC loading and three Kannada WAV transcriptions succeeded after an isolated PyArrow pin. See [current results, exact outputs, compatibility, tests and commands](ASR_RESULTS.md). No repeat approval is needed for this Kannada checkpoint. Hindi and later speech/UI/TTS work remain deferred.

The remaining sections preserve the **2026-11-23 pre-download feasibility record**, including access failures and conditions that applied then; they are not current blockers or renewed permission requests.

Inspected 2026-11-23 for R01/R02/R07/R08 and Q01/Q02. **No ASR checkpoint has been downloaded or executed.** Audio preparation, a local-only adapter/CLI and reference-based metric code are implemented and model-free tested. The next step is gated model access and explicit download approval. Stage 2.5's reviewer files remain unreviewed and unchanged.

## Model comparison: official evidence

| Candidate | Official model card / format | Pinned revision | Listed weight/assets size | Current authenticated access |
| --- | --- | --- | ---: | --- |
| Kannada monolingual | [AI4Bharat Kannada](https://huggingface.co/ai4bharat/indicconformer_stt_kn_hybrid_ctc_rnnt_large); hybrid CTC/RNNT, .nemo | `c42a17ebe0c461cb230664c2e46c42f381973a5b` | 523,192,320 bytes (523.2 MB, 499.0 MiB) checkpoint | 403 |
| Hindi monolingual | [AI4Bharat Hindi](https://huggingface.co/ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large); hybrid CTC/RNNT, .nemo | `deada84ce880997c56ee933aa21571d768264700` | 523,192,320 bytes checkpoint | 403 |
| 600M multilingual | [AI4Bharat multilingual](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual); custom Transformers/ONNX wrapper, CTC/RNNT | `2a77d305038dfc502fd9464e7d028b90381976cb` | 2,556,502,929 bytes across 404 listed files (~2.56 GB) | 403 |

[Credential-free metadata inventory](verification/ASR_OPTIONS_2026-11-23.json) records exact filenames, sizes, revisions and authenticated **HEAD metadata** results without retrieving weight bytes. Model metadata/listing access is public, but actual file metadata is denied with the current token. Each card identifies MIT and gated information-sharing conditions. The downloaded weight/archive license/config must still be reviewed after access; no terms were accepted on the user's behalf. Approval/access for IndicTrans2 does not carry over to ASR.

The monolingual cards describe a roughly 120M-parameter encoder, 17 conformer blocks and a hybrid decoder. They document CPU-or-CUDA selection and explicit CTC or RNNT decoding with language_id `kn` or `hi`, batch size one. Their input text says “16000 KHz”; the actual conversion command is **16,000 Hz** mono WAV, which is the interpretation used here. Their example model ID omits `ctc` although the repository ID includes it; the local archive filename also omits it. The adapter uses the approved local archive path rather than guessing a Hub ID.

The multilingual model has a 600M parameter architecture and custom ONNX assets. It supports both languages but is larger and has a different runtime. The card's installation snippet includes both CPU and GPU ONNX Runtime packages; do not copy that combination into our CPU environment. No claim is made that all listed assets are required for a CTC-only subset: the gated custom files could not be accessed to validate a minimal subset. No alternate model recommended by a model-card notice is silently substituted.

## Recommendation and memory budget

**Start with the Kannada monolingual checkpoint, CTC greedy decoding, batch size one, local short WAV only.** Fetch only `indicconformer_stt_kn_hybrid_rnnt_large.nemo` plus its card/license metadata as available. Proposed location:

`/home/aaditya24004/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo`

Expected checkpoint transfer is **523.2 MB**. Reserve several GiB beyond that for archive extraction, framework libraries, caches and temporary data. A later Hindi attempt would require a separately selected ~523 MB checkpoint; do not approve or download it by inference from Kannada approval.

WSL inspection: 7.4 GiB total RAM, ~6.5 GiB available, 2 GiB swap; C: ~148 GiB free. CPU is the previously verified Ryzen 7 5700U; x86_64, no CUDA runtime configured. The running translation server remains operational. Model weight magnitude is roughly 0.5 GiB on disk, but this is **not runtime peak RAM**. As a planning estimate, allow multiple GiB for Python/NeMo/torch plus restoration copies/activations; prefer at least ~4 GiB free for a first 5-10-second CPU attempt. No publisher CPU RAM minimum/latency guarantee was found. Actual peak RAM and CPU feasibility must be measured, and the estimate is not a promise.

Do not hold translation, Kannada ASR and Hindi ASR simultaneously for this milestone. After approval, stop only the known Bhasha translation process if its loaded weights reduce headroom, run one ASR process/language, record peak process RSS, exit it, then restore translation service if it was stopped. No running service was stopped during this feasibility task. CTC avoids RNNT decoding's extra work but the archive still contains hybrid-model components; installation/restoration can still import RNNT-related dependencies.

## Compatibility: confirmed conflict, unconfirmed full runtime

The existing translation environment is still `/home/aaditya24004/.venvs/bhasha-model`: Python 3.12.16, torch 2.6.0+cpu, transformers 4.51.3, huggingface-hub 0.36.2. Both system Python installations remain unchanged. ffmpeg was not found on WSL PATH; it is not required by the new WAV/SciPy preprocessing path.

The monolingual cards require the [AI4Bharat NeMo fork](https://github.com/AI4Bharat/NeMo/tree/nemo-v2). Pinned source revision: `8dce88cf8e94963e2033c3137f7b9993b51db88a`. The branch is named `nemo-v2`, but [package_info.py](https://github.com/AI4Bharat/NeMo/blob/8dce88cf8e94963e2033c3137f7b9993b51db88a/nemo/package_info.py) reports version **1.23.0rc0**. Do not assume this is upstream NeMo 2.x.

- [Base requirements](https://github.com/AI4Bharat/NeMo/blob/8dce88cf8e94963e2033c3137f7b9993b51db88a/requirements/requirements.txt) pin **huggingface_hub==0.23.2**. Transformers 4.51.3 in translation requires Hub >=0.30.0, so installing the official fork there would conflict. Isolation is required.
- Base requirements also include torch, numba, ONNX and unconditional triton. ASR extras bring audio/scientific packages and Lightning/common extras (including transformers, datasets and sentencepiece). CPU-only intent does not automatically remove GPU-oriented build/import dependencies.
- [Setup script](https://github.com/AI4Bharat/NeMo/blob/8dce88cf8e94963e2033c3137f7b9993b51db88a/setup.py) imports `distutils` (removed from standard Python 3.12; setuptools may provide compatibility). Its listed Python classifier is 3.10; a full Python 3.12 import is **not verified**.
- The official `reinstall.sh` uninstalls packages and installs `[all]`, including unrelated collections. It was inspected and **not executed**. No TTS collection is needed. A later install should use only `[asr]` in isolation.
- Public hybrid CTC source was reviewed: `cur_decoder`, `language_id`, batch-one `transcribe` and CTC paths exist at the pinned revision. Its annotated return structures are broader than the model-card example, so actual checkpoint output structure must be checked; our adapter rejects unexpected output rather than guessing text.

Created `/home/aaditya24004/.venvs/bhasha-asr` using the already-installed managed Python 3.12.16. Installed only **numpy 1.26.4**, **scipy 1.13.1**, the existing editable project and lightweight Flask dependencies, to test preprocessing. NeMo, torch and torchaudio are **not installed in this ASR venv yet**. No runtime compatibility or real restoration is claimed.

`requirements/asr-cpu-candidate.txt` pins the NeMo fork and a **proposed** isolated CPU combination, including torch/torchaudio 2.6.0, transformers 4.40.2 and Hub 0.23.2. These choices avoid the known translation conflict, but they are not a solved/full import-tested lockfile. Old NeMo imports, Python 3.12, torch 2.6 checkpoint-loading defaults, compiled dependencies or CPU support may require adjustments **only in the ASR venv**. Do not apply these candidate pins to the working translator. Full installation/restoration is deferred to the approved model attempt; failure must be reported, not hidden by replacing the model.

Gated `.nemo` config/tokenizer contents and multilingual custom code remain inaccessible (403). The NeMo archive may specify serialized classes/artifacts that must be reviewed and restricted to the approved source. Do not disable torch deserialization protections globally or execute unreviewed remote code just to force loading.

## Implemented audio/adapter boundary

- `audio.py` accepts bounded local PCM WAV only (20 MiB, 30 seconds, 8-96 kHz, mono/stereo, 8/16/24/32-bit integer PCM). Invalid, truncated, empty and exactly silent audio are explicit failures. Compressed formats and float WAV are rejected. Nonzero data is not proof of speech; no VAD or streaming is claimed.
- Stereo is averaged; samples become mono signed 16-bit PCM. Optional SciPy polyphase low-pass resampling produces 16 kHz audio. Opposite-phase stereo can cancel; clipping/resampling and quality require inspection for real recordings. No medical content is inferred during preparation.
- [Actual preprocessing-only evidence](verification/ASR_AUDIO_PREPARATION_2026-11-23.json): 8, 16, 44.1 and 48 kHz stereo **non-speech signal fixtures** converted to 16 kHz mono PCM16 with expected frame counts using real SciPy. These are unit-test signals, not fabricated speech/audio references or ASR results. No signal files were delivered as speech samples.
- `providers/indicconformer.py` implements the existing `SpeechRecognizer.transcribe(bytes, Language, media_type=...) -> str` interface and a measured local-file method. It selects one explicit Hindi/Kannada checkpoint per instance, restores lazily from a local `.nemo`, reuses it under a lock, sets CPU/CTC, and never calls `from_pretrained` or Hub downloads. Temporary prepared WAVs are cleaned up. Missing model/runtime or inference/output-shape failures are explicit; no transcript is invented.
- `transcribe.py` is a standalone CLI; it is not connected to Flask or the review flow yet. The model-specific implementation is verified only through explicit unit doubles until genuine weights run. Flask's existing status still reports ASR unconfigured.

## Reference-based evaluation readiness

`evaluation/asr.py` provides Levenshtein WER/CER. Normalization is NFC + Unicode casefold + whitespace collapse. It preserves punctuation, digits and Hindi/Kannada vowel/combining marks; CER excludes whitespace and counts code points, **not grapheme clusters**. Thus a combining-mark difference contributes to CER, and identical number meanings in different forms are not automatically equated. Raw recognized text remains unmodified. Punctuation-sensitive rates can differ from other published normalizers; record the exact rules with every comparison. WER can exceed 100% due to insertions.

`scripts/evaluate_asr.py` requires actual nonempty reference transcripts with `reference_status: verified`, provenance, license/consent and explicit language for each unique local WAV record. [Manifest structure](../data/schemas/asr_manifest.schema.json). No reference records or speech samples have been invented. The status label itself is not proof of correct consent/reference: verify that evidence manually before using a record. Use a small appropriately licensed public read-speech clip or consented fictional team recording after approval, then verify the actual transcript. Healthcare/noise/code-switching samples need real, licensed/consented recordings; absence of such samples is a coverage gap.

The runner records actual recognized text, load/inference/turn latency, per-example and micro WER/CER, failures and Linux process peak RSS. Failed/unprocessed cases remain visible and are excluded from scored denominators explicitly. Critical-term, number and negation accuracy remain null until actual critical-fact annotations and review exist; edit rates alone do not establish clinical information retention. No actual WER/CER, speech latency, model-load time or ASR peak RAM is reported at this gate.

## Current commands and post-approval commands

Read-only check; no weights retrieved:

```powershell
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model/bin/python /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/inspect_asr_options.py --output /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tmp/asr-options-repeat.json
.\.venv\Scripts\python.exe -m bhasha_bridge.transcribe --help
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

After explicit checkpoint approval, the next execution will first recheck access, obtain only the pinned Kannada archive into the stated Linux directory with checksum/revision evidence, and validate the isolated NeMo runtime. These are the proposed package commands, **not a verified installation recipe yet**:

```powershell
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-asr/bin/python -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-asr/bin/python -m pip install -r /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/requirements/asr-cpu-candidate.txt
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-asr/bin/python -m pip check
```

Only after runtime imports, archive review and actual sample availability, a single Kannada transcription can be attempted (replace the WAV path with actual licensed/consented audio):

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-asr/bin/python -m bhasha_bridge.transcribe --language kn --checkpoint /home/aaditya24004/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo --wav /path/to/actual-consented.wav
```

Actual recognized text goes to stdout; model/language/decoding and load/inference times are separate stderr metadata. This command will currently fail without the checkpoint/runtime/audio. It is not a demonstration of successful speech recognition.

For an actual manifest after collection and transcript verification, run:

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled OMP_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-asr/bin/python /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/evaluate_asr.py --language kn --checkpoint /home/aaditya24004/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo --manifest /path/to/verified-manifest.json --output /path/to/new-asr-results.json
```

Keep real recordings under ignored `data/raw` or an agreed private Linux directory. Do not add raw patient recordings, credentials or checkpoints to Git. The optional real ASR test requires `BHASHA_RUN_ASR_INTEGRATION=1`, `BHASHA_ASR_LANGUAGE`, `BHASHA_ASR_CHECKPOINT` and `BHASHA_ASR_WAV` and is separate from the model-free suite; it has not run here.

## Historical approval/access checkpoint (cleared for Kannada on 2026-12-08)

1. The user must review and accept the gated Kannada model's terms on the official model page using their own account. Existing Linux login can remain; no token should be pasted in chat or source. The current authenticated check is 403, so acceptance/token permission still needs verification.
2. **Ask for explicit approval to download the pinned 523.2 MB Kannada checkpoint to the Linux destination above.** Prior translation checkpoint approval is not ASR approval.
3. After approval/access, install/import-check only the isolated ASR runtime, inspect the actual archive, attempt one short licensed/consented Kannada WAV, report genuine output and performance/failures, then assess whether Hindi needs its own approval. No TTS or clinical correctness claim follows automatically.

## Verification and preservation

70 model-free tests passed on Windows and in the isolated ASR environment, including all 58 Stage 2.5 checks. New tests cover PCM widths/stereo, bounded validation, resampling invocation, unavailable provider, explicit languages, lazy reuse, temporary cleanup, output failures and reference metrics. Real SciPy conversion at four input rates passed as described above. Python compilation and translation/ASR venv dependency checks passed. Real ASR tests and full NeMo import/restore are intentionally pending. The unchanged Flask app, text provider/model, glossary experiment and human-review artifacts were preserved. No new speech checkpoint or public audio dataset was downloaded.

Explicit integration discovery without opt-in reported **five skips** (four existing translation integrations and one new ASR integration); these are not inference passes. Both system interpreters remain at Windows 3.14.7 and Ubuntu 3.14.4. Existing localhost health responds with ASR unconfigured and full speech readiness false. No user-facing frontend or current ASR readiness claim was changed.
