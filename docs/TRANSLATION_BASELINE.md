# IndicTrans2 model and inference notes

Current status, 2026-11-22: **Stage 1 is complete**. The actual approved checkpoint ran in both directions through the provider, CLI, Flask and Windows browser interface. Use [current WSL commands](WSL_SETUP.md) and [real results](BASELINE_RESULTS.md); this file records the model choice and implementation contract.

## Authoritative sources and checkpoint

- [AI4Bharat IndicTrans2 HF interface](https://github.com/AI4Bharat/IndicTrans2/tree/main/huggingface_interface) lists base Indic-Indic 1B and distilled Indic-Indic 320M models. Hindi and Kannada are supported using `hin_Deva` and `kan_Knda`; one Indic-Indic checkpoint handles both directions without a separate external English pivot service.
- Selected: [ai4bharat/indictrans2-indic-indic-dist-320M](https://huggingface.co/ai4bharat/indictrans2-indic-indic-dist-320M), revision `ffb7582b6d43791f1fb26b2153fc065f2e9ea575`. The user approved this approximately 1.3 GB snapshot and completed gated access.
- The model card and downloaded LICENSE identify MIT. Source notices are retained. The exact file hashes and safetensors checksum verification are in [the acquisition manifest](verification/INDICTRANS2_SNAPSHOT_2026-11-22.json). The duplicate `.bin` checkpoint was not downloaded.
- [Official example](https://github.com/AI4Bharat/IndicTrans2/blob/main/huggingface_interface/example.py): IndicProcessor preprocessing -> tokenizer -> pretrained seq2seq generation -> decode -> target-language postprocessing. Our adapter retains standard toolkit normalization/entity processing; it does not add the future healthcare glossary.
- [IndicTransToolkit prerequisites](https://github.com/VarunGumma/IndicTransToolkit#pre-requisites) specify Linux/macOS rather than tested native Windows. Managed Python 3.12.16 inside Ubuntu WSL was used, preserving both system Python installations.

## Compatibility proven on this machine

CPU torch 2.6.0+cpu, transformers 4.51.3, IndicTransToolkit 1.1.1, numpy 2.2.6 and sentencepiece 0.2.1 installed and executed the model successfully. [The full version freeze](../requirements/model-cpu-py312.lock.txt) includes tokenizers 0.21.4, huggingface-hub 0.36.2 and safetensors 0.8.0. These are tested pins, not claims about latest releases or every Windows/Linux configuration. No model-code/dependency compatibility patch was required for real inference.

The old upstream install script's Python 3.9/CUDA/FlashAttention recipe was not run. No FlashAttention, bitsandbytes, ASR or TTS package was added for this CPU baseline. The Windows Python 3.14.7 Flask environment has no AI dependencies; Ubuntu system Python 3.14.4 was not downgraded. Reproduce the working Linux runtime with the current setup guide rather than recreating a separate Ubuntu 24.04 distro.

## Provider and runtime boundary

`IndicTrans2Translator.translate(text, Direction) -> str` implements the existing `Translator` contract. Only `hi->kn` and `kn->hi` are accepted. Unicode text is not encoded to ASCII or silently replaced. Empty/whitespace text and invalid directions fail before model loading.

The adapter takes a real local model directory, never a Hub ID fallback. Both HF loaders use `local_files_only=True` and require explicit trust of the reviewed local custom Python source. No import, Flask startup, CI or unit test fetches weights. The first valid request imports optional libraries and loads model/tokenizer; the same provider instance reuses them. Per-request processors prevent stale standard entity mappings after errors, and a lock serializes model use.

Weights and custom model source are unmodified. CPU inference uses FP32/eager attention/eval/inference mode, five beams and no sampling. The adapter checks its 256-token input limit rather than silently truncating, and caps generation at 256 new tokens. The first-run loading/translation timings and Linux process high-water RSS are in the results report. Long paragraph completeness and other concurrency settings were not established.

Typed errors distinguish invalid input, unavailable runtime/model load and inference failure. Flask returns corresponding explicit JSON errors and never emits a fabricated translation. No patient/session database or utterance logging was added. The optional download script is separate from all inference paths.

## CLI, web and readiness

The CLI supports `--source`, `--target`, `--text` or UTF-8 `--text-file`, `--model-dir`, CPU/CUDA selection and `--trust-model-code`. It prints actual generated text to stdout and separate source/settings/load/inference metadata to stderr. The local acquisition manifest identifies the revision; it is not rehashed on every call. Exit codes remain 0 success, 2 input, 3 provider unavailable and 4 inference failure.

Flask constructs one lazy provider when `BHASHA_MODEL_DIR` is configured. `POST /api/translate` returns the actual text and timings. The matching page retains the original design and only enables text controls. `/health` exposes text readiness separately from the unavailable speech pipeline. See [the architecture](ARCHITECTURE.md) and [exact execution commands](WSL_SETUP.md).

## Research and clinical boundaries

The real probe inputs are fictional/unverified and have no gold target references. Apparent preservation of the tested terms/numbers/negations is an observation needing native review, not clinical validation or a medical-term preservation score. Stage 1 did not implement glossary protection or the later full evaluation harness. Dialects, real patient data, ASR and TTS remain outside this task. See [all raw outputs and limitations](BASELINE_RESULTS.md).
