"""Model-independent contracts shared by the web shell and optional adapters."""

from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class Language(str, Enum):
    HINDI = "hi"
    KANNADA = "kn"


@dataclass(frozen=True)
class Direction:
    source: Language
    target: Language

    def __post_init__(self) -> None:
        if not isinstance(self.source, Language) or not isinstance(self.target, Language):
            raise ValueError("Use Language.HINDI or Language.KANNADA explicitly.")
        if self.source == self.target:
            raise ValueError("Interpretation requires Hindi to Kannada or Kannada to Hindi.")


class ProviderUnavailableError(RuntimeError):
    """A model provider has not been explicitly configured."""


class TranslationInputError(ValueError):
    """Text or language direction cannot be accepted for translation."""


class ModelLoadingError(ProviderUnavailableError):
    """The optional translation runtime or local model could not be loaded."""


class TranslationInferenceError(RuntimeError):
    """A configured translation model failed to produce a usable result."""


class SpeechRecognizer(Protocol):
    def transcribe(self, audio: bytes, language: Language, *, media_type: str) -> str:
        """Transcribe an agreed audio format; format/conversion contract is still Q02."""
        ...


class Translator(Protocol):
    def translate(self, text: str, direction: Direction) -> str:
        """Translate text; no glossary policy is embedded in this adapter contract."""
        ...


@dataclass(frozen=True)
class SynthesizedAudio:
    content: bytes
    media_type: str


class TtsLoadingError(ProviderUnavailableError):
    """The optional TTS runtime or local model could not be loaded."""


class TtsInferenceError(RuntimeError):
    """A configured TTS model failed to produce usable audio."""


class SpeechSynthesizer(Protocol):
    def synthesize(self, text: str, language: Language) -> SynthesizedAudio:
        """Internal provider call; a future turn service must enforce confirmation."""
        ...


class UnconfiguredTranslator:
    """Explicit failure boundary, never a pretend or pass-through translator."""

    def translate(self, text: str, direction: Direction) -> str:
        raise ProviderUnavailableError(
            "Translation is not configured. Integrate IndicTrans2 in the text-baseline stage."
        )
