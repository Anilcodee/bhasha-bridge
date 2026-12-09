"""Local-only open VITS TTS adapter (R02, R06). No Hub/network calls during inference."""

from array import array
from dataclasses import dataclass
import gc
from importlib import import_module
import io
import math
from pathlib import Path
import sys
from threading import Lock
from time import perf_counter
from typing import Any, Callable
import wave

from bhasha_bridge.contracts import (
    Language,
    SynthesizedAudio,
    TtsInferenceError,
    TtsLoadingError,
)

MODEL_IDS = {
    Language.HINDI: ("facebook/mms-tts-hin", "main"),
    Language.KANNADA: ("facebook/mms-tts-kan", "main"),
}


@dataclass(frozen=True)
class TtsConfig:
    hi_dir: Path | None = None
    kn_dir: Path | None = None
    device: str = "cpu"
    max_loaded: int = 1
    max_input_chars: int = 4000

    def __post_init__(self) -> None:
        if self.device not in ("cpu", "cuda"):
            raise ValueError("device must be cpu or cuda")
        if type(self.max_loaded) is not int or self.max_loaded < 1:
            raise ValueError("max_loaded must be a positive integer")
        if type(self.max_input_chars) is not int or self.max_input_chars < 1:
            raise ValueError("max_input_chars must be a positive integer")


@dataclass(frozen=True)
class TtsResult:
    audio: SynthesizedAudio
    load_seconds: float
    inference_seconds: float
    audio_seconds: float


@dataclass
class _TtsRuntime:
    torch: Any
    tokenizer: Any
    model: Any
    sampling_rate: int


def _encode_pcm16_wav(samples: Any, rate: int) -> tuple[bytes, float]:
    values = samples.tolist() if hasattr(samples, "tolist") else list(samples)
    if not values:
        raise TtsInferenceError("TTS produced empty waveform")
    if rate <= 0:
        raise TtsInferenceError("Invalid TTS sampling rate")
    pcm = array("h")
    for s in values:
        val = float(s)
        if not math.isfinite(val):
            raise TtsInferenceError("TTS produced nonfinite waveform samples")
        pcm.append(max(-32768, min(32767, round(max(-1.0, min(1.0, val)) * 32767))))
    if sys.byteorder != "little":
        pcm.byteswap()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as dst:
        dst.setnchannels(1)
        dst.setsampwidth(2)
        dst.setframerate(int(rate))
        dst.writeframes(pcm.tobytes())
    return buf.getvalue(), len(values) / float(rate)


def _load_vits_runtime(model_dir: Path, device: str) -> _TtsRuntime:
    model_dir = Path(model_dir).expanduser().resolve()
    if not model_dir.is_dir() or not (model_dir / "config.json").is_file():
        raise TtsLoadingError("Local TTS model directory is missing or incomplete (config.json required).")
    try:
        torch = import_module("torch")
        transformers = import_module("transformers")
    except (ImportError, OSError) as exc:
        raise TtsLoadingError("Optional TTS dependencies are unavailable in this environment.") from exc
    if device == "cuda" and not torch.cuda.is_available():
        raise TtsLoadingError("CUDA was requested for TTS but is unavailable.")
    local_options = {"local_files_only": True}
    tokenizer = transformers.AutoTokenizer.from_pretrained(str(model_dir), **local_options)
    model = transformers.VitsModel.from_pretrained(str(model_dir), **local_options).to(device)
    model.eval()
    rate = int(getattr(model.config, "sampling_rate", 16000))
    return _TtsRuntime(torch, tokenizer, model, rate)


class LocalVitsSynthesizer:
    """Lazy, local-only VITS synthesizer with memory-bounded language swapping."""

    def __init__(
        self,
        config: TtsConfig | None = None,
        *,
        _loader: Callable[[Path, str], _TtsRuntime] | None = None,
    ) -> None:
        self.config = config or TtsConfig()
        self._loader = _loader or _load_vits_runtime
        self._dirs: dict[Language, Path] = {}
        if self.config.hi_dir is not None:
            self._dirs[Language.HINDI] = Path(self.config.hi_dir)
        if self.config.kn_dir is not None:
            self._dirs[Language.KANNADA] = Path(self.config.kn_dir)
        self._runtimes: dict[Language, _TtsRuntime] = {}
        self._order: list[Language] = []
        self._lock = Lock()

    @property
    def loaded(self) -> bool:
        return bool(self._runtimes)

    @property
    def configured_languages(self) -> list[str]:
        return sorted(lang.value for lang in self._dirs)

    def synthesize(self, text: str, language: Language) -> SynthesizedAudio:
        return self.synthesize_measured(text, language).audio

    def synthesize_measured(self, text: str, language: Language) -> TtsResult:
        if not isinstance(text, str) or not text.strip() or len(text) > self.config.max_input_chars:
            raise ValueError("Provide nonempty text within the TTS character limit.")
        if not isinstance(language, Language):
            raise ValueError("Select Language.HINDI or Language.KANNADA explicitly.")
        if language not in self._dirs:
            raise TtsLoadingError(f"No local TTS model directory configured for {language.value}.")

        with self._lock:
            load_seconds = 0.0
            runtime = self._runtimes.get(language)
            if runtime is None:
                while len(self._order) >= self.config.max_loaded and self._order:
                    oldest = self._order.pop(0)
                    self._runtimes.pop(oldest, None)
                    gc.collect()
                load_start = perf_counter()
                try:
                    runtime = self._loader(self._dirs[language], self.config.device)
                except TtsLoadingError:
                    raise
                except Exception as exc:
                    raise TtsLoadingError("Local TTS loading failed; check local files and memory.") from exc
                load_seconds = perf_counter() - load_start
                self._runtimes[language] = runtime
                self._order.append(language)

            try:
                if self.config.device == "cuda":
                    runtime.torch.cuda.synchronize()
                inference_start = perf_counter()
                inputs = runtime.tokenizer(text, return_tensors="pt")
                if hasattr(inputs, "to"):
                    inputs = inputs.to(self.config.device)
                with runtime.torch.inference_mode():
                    output = runtime.model(**inputs)
                waveform = output.waveform[0]
                if hasattr(waveform, "detach"):
                    waveform = waveform.detach().cpu()
                wav_bytes, audio_seconds = _encode_pcm16_wav(waveform, runtime.sampling_rate)
                if self.config.device == "cuda":
                    runtime.torch.cuda.synchronize()
                inference_seconds = perf_counter() - inference_start
            except TtsInferenceError:
                raise
            except Exception as exc:
                raise TtsInferenceError("TTS synthesis failed; no audio output generated.") from exc

            return TtsResult(
                audio=SynthesizedAudio(wav_bytes, "audio/wav"),
                load_seconds=load_seconds,
                inference_seconds=inference_seconds,
                audio_seconds=audio_seconds,
            )
