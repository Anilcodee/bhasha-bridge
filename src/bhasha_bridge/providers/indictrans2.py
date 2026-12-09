"""Local-only IndicTrans2 baseline adapter (R01-R03); no healthcare adaptation.

The processing order follows AI4Bharat's HF interface and IndicTransToolkit.
All heavyweight imports and model loading are deferred until a valid request.
"""

from dataclasses import dataclass
from importlib import import_module
import json
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Any, Callable

from bhasha_bridge.contracts import (
    Direction,
    Language,
    ModelLoadingError,
    TranslationInferenceError,
    TranslationInputError,
)

MODEL_ID = "ai4bharat/indictrans2-indic-indic-dist-320M"
REFERENCE_REVISION = "ffb7582b6d43791f1fb26b2153fc065f2e9ea575"
MODEL_LANGUAGE_CODES = {Language.HINDI: "hin_Deva", Language.KANNADA: "kan_Knda"}


@dataclass(frozen=True)
class IndicTrans2Config:
    model_dir: Path | None = None
    device: str = "cpu"
    trust_model_code: bool = False
    max_input_tokens: int = 256
    max_new_tokens: int = 256
    num_beams: int = 5

    def __post_init__(self) -> None:
        if self.device not in ("cpu", "cuda"):
            raise ValueError("device must be cpu or cuda")
        for name in ("max_input_tokens", "max_new_tokens", "num_beams"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")


@dataclass
class _Runtime:
    torch: Any
    tokenizer: Any
    model: Any
    processor_factory: Callable[[], Any]


@dataclass(frozen=True)
class TranslationResult:
    text: str
    load_seconds: float
    inference_seconds: float


def _load_runtime(config: IndicTrans2Config) -> _Runtime:
    """Load an explicitly supplied local snapshot, never a Hub ID or URL."""
    if config.model_dir is None:
        raise ModelLoadingError("No local model configured. Supply --model-dir; see docs/TRANSLATION_BASELINE.md.")
    model_dir = Path(config.model_dir).expanduser().resolve()
    if not model_dir.is_dir() or not (model_dir / "config.json").is_file():
        raise ModelLoadingError("Model directory is missing or incomplete (config.json required).")
    if not (model_dir / "model.safetensors").is_file():
        raise ModelLoadingError("Local model.safetensors is required; this provider does not download weights.")
    if not config.trust_model_code:
        raise ModelLoadingError("IndicTrans2 requires its custom Python code. Review it, then use --trust-model-code.")

    try:
        torch = import_module("torch")
        transformers = import_module("transformers")
        processor_module = import_module("IndicTransToolkit.processor")
    except (ImportError, OSError) as exc:
        raise ModelLoadingError("Optional model dependencies are unavailable. Use the separate Linux model environment.") from exc

    if config.device == "cuda" and not torch.cuda.is_available():
        raise ModelLoadingError("CUDA was requested but is unavailable; use --device cpu on this machine.")
    local_options = {"local_files_only": True, "trust_remote_code": True}
    tokenizer = transformers.AutoTokenizer.from_pretrained(str(model_dir), **local_options)
    model = transformers.AutoModelForSeq2SeqLM.from_pretrained(
        str(model_dir),
        **local_options,
        use_safetensors=True,
        torch_dtype=torch.float32 if config.device == "cpu" else torch.float16,
        attn_implementation="eager",
    ).to(config.device)
    model.eval()
    return _Runtime(torch, tokenizer, model, lambda: processor_module.IndicProcessor(inference=True))


class IndicTrans2Translator:
    """Implements Translator with per-instance lazy reuse and serialized processing.

    Each call gets a fresh processor so failed calls cannot leave stale entity
    mappings. A lock serializes model/tokenizer use. Test doubles enter via _loader.
    Flask may construct one instance at startup; only valid text requests load it.
    """

    def __init__(
        self,
        config: IndicTrans2Config | None = None,
        *,
        _loader: Callable[[IndicTrans2Config], _Runtime] | None = None,
    ) -> None:
        self.config = config or IndicTrans2Config()
        self._loader = _loader or _load_runtime
        self._runtime: _Runtime | None = None
        self._lock = Lock()

    @property
    def loaded(self) -> bool:
        return self._runtime is not None

    def model_info(self) -> dict:
        revision = "not independently verified"
        if self.config.model_dir is not None:
            try:
                manifest = json.loads((Path(self.config.model_dir).expanduser() / "bhasha_snapshot_manifest.json").read_text(encoding="utf-8"))
                if (manifest.get("model_id") == MODEL_ID and
                        manifest.get("revision") == REFERENCE_REVISION and
                        manifest.get("weights_sha256_verified_against_hub") is True):
                    revision = manifest["revision"]
            except (OSError, ValueError, AttributeError):
                pass
        return {
            "model_id": MODEL_ID,
            "reference_revision": REFERENCE_REVISION,
            # Source record from approved acquisition; weights are not rehashed on every call.
            "local_artifact_revision": revision,
            "provenance_scope": "Local download manifest; no per-request rehash",
            "model_dir": str(self.config.model_dir) if self.config.model_dir is not None else None,
            "device": self.config.device,
            "dtype": "float32" if self.config.device == "cpu" else "float16",
            "attention": "eager",
            "num_beams": self.config.num_beams,
            "do_sample": False,
            "max_input_tokens": self.config.max_input_tokens,
            "max_new_tokens": self.config.max_new_tokens,
            "loaded": self.loaded,
        }

    def translate(self, text: str, direction: Direction) -> str:
        return self.translate_measured(text, direction).text

    def translate_measured(self, text: str, direction: Direction) -> TranslationResult:
        if not isinstance(text, str) or not text.strip():
            raise TranslationInputError("Input text must be a nonempty Unicode string.")
        if not isinstance(direction, Direction):
            raise TranslationInputError("Use an explicit Hindi/Kannada Direction.")
        try:
            Direction(direction.source, direction.target)
        except ValueError as exc:
            raise TranslationInputError("Only hi->kn and kn->hi are supported.") from exc
        source_code = MODEL_LANGUAGE_CODES[direction.source]
        target_code = MODEL_LANGUAGE_CODES[direction.target]

        with self._lock:
            load_seconds = 0.0
            if self._runtime is None:
                load_start = perf_counter()
                try:
                    runtime = self._loader(self.config)
                except ModelLoadingError:
                    raise
                except Exception as exc:
                    raise ModelLoadingError("IndicTrans2 loading failed. Check local files, dependencies and available memory.") from exc
                self._runtime = runtime
                load_seconds = perf_counter() - load_start
            runtime = self._runtime

            try:
                if self.config.device == "cuda":
                    runtime.torch.cuda.synchronize()
                inference_start = perf_counter()
                processor = runtime.processor_factory()
                prepared = processor.preprocess_batch(
                    [text], src_lang=source_code, tgt_lang=target_code
                )
                inputs = runtime.tokenizer(
                    prepared,
                    padding="longest",
                    truncation=False,
                    return_tensors="pt",
                    return_attention_mask=True,
                )
                if inputs["input_ids"].shape[-1] > self.config.max_input_tokens:
                    raise TranslationInputError("Input exceeds the configured token limit; split it into shorter text.")
                inputs = inputs.to(self.config.device)
                with runtime.torch.inference_mode():
                    generated = runtime.model.generate(
                        **inputs,
                        num_beams=self.config.num_beams,
                        num_return_sequences=1,
                        max_new_tokens=self.config.max_new_tokens,
                        do_sample=False,
                        use_cache=True,
                    )
                decoded = runtime.tokenizer.batch_decode(
                    generated, skip_special_tokens=True, clean_up_tokenization_spaces=True
                )
                translated = processor.postprocess_batch(decoded, lang=target_code)
                if len(translated) != 1 or not isinstance(translated[0], str) or not translated[0].strip():
                    raise TranslationInferenceError("IndicTrans2 returned no usable translation.")
                if self.config.device == "cuda":
                    runtime.torch.cuda.synchronize()
                inference_seconds = perf_counter() - inference_start
            except (TranslationInputError, TranslationInferenceError):
                raise
            except Exception as exc:
                # Do not expose input text in a public error or application log.
                raise TranslationInferenceError("IndicTrans2 inference failed; no translation was produced.") from exc

            return TranslationResult(translated[0], load_seconds, inference_seconds)
