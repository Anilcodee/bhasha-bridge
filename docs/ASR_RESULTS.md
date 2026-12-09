# Stage 3A: real Kannada CPU speech recognition

Executed 2026-12-08 for R01/R02/R07/R08 and Q01/Q02, following the user's explicit gated-access acceptance and download approval. **The Kannada standalone CPU CTC feasibility milestone succeeded.** This does not complete the original plan's two-language ASR integration stage. Hindi, microphone capture, Flask audio integration and TTS remain deferred.

## Acquisition and runtime

- Model: [AI4Bharat Kannada IndicConformer](https://huggingface.co/ai4bharat/indicconformer_stt_kn_hybrid_ctc_rnnt_large), MIT, authenticated gated access verified successfully without logging credentials.
- Revision: `c42a17ebe0c461cb230664c2e46c42f381973a5b`; file `indicconformer_stt_kn_hybrid_rnnt_large.nemo`; 523,192,320 bytes.
- SHA-256: `c3c461b6382097c72164b64e9af4b126f7932d9ff35b0cf9523fc4eb2873c852`, matched official LFS metadata. [Download evidence](verification/ASR_CHECKPOINT_2026-12-08.json). A second explicit check [reused the verified file](verification/ASR_CACHE_REUSE_2026-12-08.json) without another weight transfer. Partial Hub transfers also use normal resumable download behavior, never `force_download`.
- Linux checkpoint: `/home/aaditya24004/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo`, outside Git/OneDrive. No Hindi or alternative checkpoint was downloaded. The Kannada archive itself bundles aggregate tokenizers; those existing bundled assets were retained.
- Official [AI4Bharat NeMo fork](https://github.com/AI4Bharat/NeMo/tree/8dce88cf8e94963e2033c3137f7b9993b51db88a), package `1.23.0rc0`, commit `8dce88cf8e94963e2033c3137f7b9993b51db88a`. Source archive SHA-256 `82d48d966dbf399890690e8d28bb5c533cb2109ec333b6f488b627509d5735f8`. Installed `[asr]` only; `reinstall.sh` was not run.
- Isolated `/home/aaditya24004/.venvs/bhasha-asr`: Python 3.12.16, torch/torchaudio 2.6.0+cpu, NumPy 1.26.4, SciPy 1.13.1, Transformers 4.40.2, Hub 0.23.2, PyArrow 16.1.0, Lightning 2.2.5. [Full tested freeze](../requirements/asr-cpu-py312.lock.txt). Neither system Python nor the Windows Flask/WSL IndicTrans2 environments were modified.
- CPU Ryzen 7 5700U, four OMP/MKL threads, no CUDA; WSL 7.4 GiB RAM and 2 GiB swap. Inference ran offline with batch one, no worker subprocesses, explicit Kannada language ID and the model's CTC decoder. Model weights and checkpoint configuration were not changed; no vendor source patch or unsafe global torch-load override was needed.

## Compatibility findings

The initial resolved PyArrow 26.0.1 failed on import: `ImportError: pyarrow requires NumPy 2.0 or newer, found 1.26.4`. Pinning **PyArrow 16.1.0** fixed the observed ABI mismatch; all NeMo ASR imports and real restoration then succeeded on Python 3.12.16. This is an actual import failure even though pip's resolver accepted the earlier combination. The corrected candidate requirements and full freeze record the remedy. NeMo's Hub 0.23.2 pin still conflicts with the working translation stack, so environment separation remains necessary.

The checkpoint identifies `EncDecHybridRNNTCTCBPEModel`, saved with NeMo 1.19.0. The official fork loaded it with torch 2.6.0's existing defaults. Its CTC transcription returns `(best_texts, all_texts)`; the adapter now reads the explicit best branch, retains Unicode/leading whitespace and rejects empty or unsupported results. The public decoder-switch API selects BPE-aware CTC. RNNT is not used for inference.

Nonfatal warnings: ffmpeg/avconv absent in pydub, archived training/validation/test manifests unavailable, the archived single-layer RNNT component's dropout configuration, and a deprecated CUDA-autocast API invoked disabled by preprocessing. They did not prevent the tested CPU PCM-WAV CTC path. No training/validation dataset was fetched in response to those warnings. Other audio formats, GPU execution, RNNT and Windows-native NeMo have not been validated. NeMo's declared dependencies include a large Triton wheel even for this CPU environment; it is a runtime dependency, not another model.

## Actual speech and measurements

Three real **Google FLEURS Kannada development** recordings, CC BY 4.0, with exact publisher TSV transcripts. Attribution: Google FLEURS authors, [dataset card/license](https://huggingface.co/datasets/google/fleurs), [original Kannada archive](https://storage.googleapis.com/xtreme_translations/FLEURS102/kn_in.tar.gz). The archive generation is `1651002759806397`. A bounded stream read only 2,652,160 compressed bytes, stopping after three clips and `dev.tsv`; the 2.43 GB corpus was not downloaded. The dataset viewer API had returned a scan-size-limit error, so the publisher's original archive was used.

Original float32 mono 16 kHz WAVs are preserved in `/home/aaditya24004/bhasha-asr-audio/fleurs-kn-dev`. Offline conversion uses `round(clip(x,-1,1)*32767)` into PCM16 without changing rate or duration. Original/prepared hashes and exact provenance are in [the manifest](verification/ASR_FLEURS_MANIFEST_2026-12-08.json). `reference_status: verified` here means exact transcription copied from the publisher's matching filename, **not independent native or clinical verification**.

| Clip | Audio seconds | Load seconds | Inference seconds | WER | CER |
| --- | ---: | ---: | ---: | ---: | ---: |
| fleurs-kn-dev-1512 | 23.58 | 22.882 | 2.222 | 9.09% | 1.13% |
| fleurs-kn-dev-1601 | 12.78 | 0 (reused) | 0.999 | 7.14% | 2.29% |
| fleurs-kn-dev-1519 | 11.70 | 0 (reused) | 0.858 | 21.43% | 1.53% |

**Micro WER 12.00% (6 edits / 50 reference words); micro CER 1.59% (7 / 439 reference code points).** Mean inference 1.360 s; aggregate inference/audio ratio 0.085 over 48.06 s of audio. Initial load includes imports, restore and CTC selection; inference excludes WAV preparation/loading. First turn wall time including preparation/load/inference was 25.451 s. Later turn wall times were 1.188 s and 1.027 s. First inference may include one-time framework work; these are single-run timings, not stable latency distributions.

Peak process RAM was **1,682.36 MiB** (1.64 GiB), measured with Linux `ru_maxrss` over imports, restoration and all three inferences. This is neither total WSL RAM nor Windows host RAM and does not predict concurrent ASR/MT memory. No MT model was held in that evaluation process.

All exact reference/output strings, timing, versions, normalization and denominators: [raw measured JSON](verification/ASR_KANNADA_ATTEMPT1_2026-12-08.json). [Generated readable output summary](verification/ASR_KANNADA_SUMMARY_2026-12-08.md) is reproducible without inference.

Observed string discrepancies: two `ಸ್ಫ`/`ಸ್ಪ` substitutions in clip 1512; omission of the publisher-reference word `ಬಲಿ` in clip 1601; hyphen/word segmentation and Kannada joiner/spelling differences around `ವರ್ಷ-ಗ್ಯಾಪ್ ಕೋರ್ಸ್‌ಗೆ` in clip 1519. These are automatic string observations; a Kannada reviewer must determine which differences correspond to the actual speech. Punctuation/joiner-sensitive metrics are reported unchanged rather than tuned after inspecting errors.

NFC + casefold + whitespace collapse is used for both strings. Digits, punctuation, zero-width characters and combining marks remain; CER excludes whitespace and counts code points, not graphemes. The first three archive development files were selected for feasibility, not a randomized held-out benchmark. Model-training overlap has not been excluded. Longer clips than the proposed 5–10-second healthcare turns, general topics, clean read speech and only 50 words provide limited coverage. No healthcare/code-mixed/noisy/dialect accuracy, numeric or negation retention, critical-term accuracy or clinical safety is established. Those clinical metrics stay null. Stage 2.5 review judgments remain unreviewed.

## Reproduce from Windows PowerShell

Run commands from the repository root. Existing environments and weights are ready: **no reinstall or download is needed for another transcription**. Recreating an environment is optional; use the separate ASR venv only. These setup commands use already-installed `uv`/managed Python and never change system/translation Python:

```powershell
wsl -d Ubuntu --exec bash -lc 'test -x /home/aaditya24004/.venvs/bhasha-asr/bin/python || /home/aaditya24004/.local/bin/uv venv --python 3.12 --seed /home/aaditya24004/.venvs/bhasha-asr'
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-asr/bin/python -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
wsl -d Ubuntu --exec bash -lc 'cd /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge && /home/aaditya24004/.venvs/bhasha-asr/bin/python -m pip install -r requirements/asr-cpu-py312.lock.txt'
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-asr/bin/python -m pip check
```

The freeze is the measured package set, with relative editable path and the exact hashed NeMo source archive URL replacing its original local installation path. CPU wheel installation precedes it. The original installation used that extracted archive with `[asr]` plus the corrected core constraints; the freeze includes those resolved ASR extras explicitly. Reinstalling the freeze was not repeated after passing checks. Hub/source downloads require a network only during setup/acquisition.

Approved acquisition, resumable and checksum-checked; use the existing authenticated translation environment, with no token on the command line. Choose a new report path to retain the original evidence:

```powershell
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model/bin/python /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/download_kannada_asr.py --approved --directory /home/aaditya24004/bhasha-asr-models/kn-c42a17e --report /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tmp/asr-download-recheck.json
```

The existing public samples/manifest are already available. `scripts/prepare_fleurs_samples.py --directory /home/aaditya24004/bhasha-asr-audio/fleurs-kn-dev` can prepare/reuse them in the ASR environment. This is an explicit data-acquisition script, never called by tests/startup. Keep raw audio outside Git.

Real CLI (actual recognized text on stdout, NeMo logs/model/timings on stderr):

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-asr/bin/python -m bhasha_bridge.transcribe --language kn --checkpoint /home/aaditya24004/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo --wav /home/aaditya24004/bhasha-asr-audio/fleurs-kn-dev/8405789206067583686-pcm16.wav
```

Independent real evaluation; choose a fresh output file because the runner refuses to overwrite evidence:

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-asr/bin/python /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/evaluate_asr.py --language kn --checkpoint /home/aaditya24004/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo --manifest /home/aaditya24004/bhasha-asr-audio/fleurs-kn-dev/manifest.json --output /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tmp/asr-repeat.json
.\.venv\Scripts\python.exe scripts/summarize_asr.py --report docs/verification/ASR_KANNADA_ATTEMPT1_2026-12-08.json --output tmp/asr-summary-repeat.md
```

Real ASR integration tests (no downloads):

```powershell
wsl -d Ubuntu --exec bash -lc 'cd /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge && env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 BHASHA_RUN_ASR_INTEGRATION=1 BHASHA_ASR_LANGUAGE=kn BHASHA_ASR_CHECKPOINT=/home/aaditya24004/bhasha-asr-models/kn-c42a17e/indicconformer_stt_kn_hybrid_rnnt_large.nemo BHASHA_ASR_WAV=/home/aaditya24004/bhasha-asr-audio/fleurs-kn-dev/5295147486411257941-pcm16.wav BHASHA_ASR_MANIFEST=/home/aaditya24004/bhasha-asr-audio/fleurs-kn-dev/manifest.json /home/aaditya24004/.venvs/bhasha-asr/bin/python -m unittest discover -s tests/integration -p test_real_asr.py -v'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q src tests scripts
.\.venv\Scripts\python.exe -m pip check
```

## Verification and preserved boundaries

71 model-free tests passed separately in Windows Flask, WSL translation and WSL ASR environments. Two opt-in real ASR tests passed on the checkpoint/real WAVs, including publisher-reference scoring and reuse; four existing real IndicTrans2 integrations passed, covering bidirectional CLI/API, shared provider and glossary mode. Compilation and all three environment dependency checks passed. New regression coverage rejects malformed CTC tuple results and never uses an alternate hypothesis as a fallback.

The standalone real CLI produced the same Kannada text for clip 1519, with 20.656 s load and 0.950 s inference in its separate invocation. That smoke timing is separate from the three-clip evaluation. All measured outputs are actual pretrained inference, with no reference-fed corrections or replacement transcript.

The unchanged Flask text server is available at `http://127.0.0.1:5055/`; Windows HTTP root check returned 200. Health reports MT configured/lazy, ASR and TTS unconfigured and `inference_ready: false`. Speech controls remain disabled. Translation weights, model environment, glossary implementation, frozen paired results and unreviewed human-review CSV are preserved. No ASR Flask route, microphone capture, Hindi acquisition or TTS was added. The next stage requires the user's next instruction.

[Verification summary](verification/ASR_VERIFICATION_2026-12-08.json) records actual test counts, CLI output/metadata, resolved compatibility error and hashes of preserved research artifacts. Raw speech/weights and local execution logs remain outside Git or in ignored paths.

## Files created or updated in this continuation

- Provider and tests: `src/bhasha_bridge/providers/indicconformer.py`, `tests/test_asr.py`, `tests/integration/test_real_asr.py`.
- Explicit acquisition/data helpers: new `scripts/download_kannada_asr.py`, `scripts/inspect_fleurs_archive.py`, `scripts/prepare_fleurs_samples.py`.
- Evaluation: updated `scripts/evaluate_asr.py`; new model-free `scripts/summarize_asr.py`.
- Dependency/protection files: `requirements/asr-cpu-candidate.txt`, new `requirements/asr-cpu-py312.lock.txt`, `.gitignore` (`*.nemo`). Lightweight `pyproject.toml` is unchanged.
- Documentation: this new report; updated `README.md`, `docs/ASR_FEASIBILITY.md`, `docs/PROJECT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/WORKFLOW.md`.
- Dated evidence under `docs/verification/`: `ASR_CHECKPOINT_2026-12-08.json`, `ASR_CACHE_REUSE_2026-12-08.json`, `ASR_FLEURS_MANIFEST_2026-12-08.json`, `ASR_KANNADA_ATTEMPT1_2026-12-08.json`, `ASR_KANNADA_SUMMARY_2026-12-08.md`, `ASR_VERIFICATION_2026-12-08.json`.

No Flask, UI, translation, glossary or Stage 2/2.5 evaluation/reviewer source file was edited. There is no remaining blocker for the tested Kannada CPU WAV path. Broader speech coverage, independent review and the expressly deferred integrations remain unresolved.
