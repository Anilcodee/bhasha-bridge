"""Lazy local-only AI4Bharat NeMo adapter. Acquisition is an explicit separate step."""
from dataclasses import dataclass, replace
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from time import perf_counter

from bhasha_bridge.audio import prepare_wav, read_wav
from bhasha_bridge.contracts import Language, ProviderUnavailableError

MODEL_REVISIONS={
    Language.KANNADA:('ai4bharat/indicconformer_stt_kn_hybrid_ctc_rnnt_large','c42a17ebe0c461cb230664c2e46c42f381973a5b'),
    Language.HINDI:('ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large','deada84ce880997c56ee933aa21571d768264700'),
}


class AsrLoadingError(ProviderUnavailableError):pass
class AsrInferenceError(RuntimeError):pass


@dataclass(frozen=True)
class AsrResult:
    text: str
    load_seconds: float
    inference_seconds: float
    audio_seconds: float
    preprocessing_seconds: float = 0.0


def _load_checkpoint(path):
    try:
        torch=import_module('torch')
        asr=import_module('nemo.collections.asr')
        model=asr.models.ASRModel.restore_from(restore_path=str(path),map_location=torch.device('cpu'))
        model.freeze();model.eval();model.to('cpu')
        model.change_decoding_strategy(decoder_type='ctc')
        return model
    except Exception as exc:
        raise AsrLoadingError('Local ASR restoration failed; check the isolated NeMo runtime and checkpoint') from exc


class IndicConformerRecognizer:
    """One explicit language/checkpoint per instance. No Hub calls or simultaneous models."""
    def __init__(self,language: Language,checkpoint: Path|None=None,*,_loader=None):
        if not isinstance(language,Language):raise ValueError('Select Language.HINDI or Language.KANNADA')
        self.language=language
        self.checkpoint=Path(checkpoint) if checkpoint is not None else None
        self._loader=_loader or _load_checkpoint
        self._model=None;self._lock=Lock()

    @property
    def loaded(self):return self._model is not None

    def transcribe(self,audio: bytes,language: Language,*,media_type: str)->str:
        if media_type not in ('audio/wav','audio/x-wav'):raise ValueError('Only PCM WAV is accepted')
        if language!=self.language or not isinstance(language,Language):raise ValueError('Language does not match this checkpoint')
        return self.transcribe_measured(audio).text

    def transcribe_measured(self,audio: bytes)->AsrResult:
        start=perf_counter();prepared=prepare_wav(audio)
        elapsed=perf_counter()-start
        return replace(self._recognize(prepared),preprocessing_seconds=elapsed)

    def transcribe_file(self,path: Path)->AsrResult:
        start=perf_counter();prepared=read_wav(path)
        elapsed=perf_counter()-start
        return replace(self._recognize(prepared),preprocessing_seconds=elapsed)

    def _recognize(self,prepared):
        with self._lock:
            load=0.
            if self._model is None:
                if self.checkpoint is None or self.checkpoint.suffix!='.nemo' or not self.checkpoint.is_file():
                    raise AsrLoadingError('Configure an approved local .nemo checkpoint; no download is performed')
                start=perf_counter()
                try:self._model=self._loader(self.checkpoint)
                except AsrLoadingError:raise
                except Exception as exc:raise AsrLoadingError('ASR provider could not load') from exc
                load=perf_counter()-start
            try:
                with TemporaryDirectory(prefix='bhasha-asr-') as folder:
                    path=Path(folder)/'turn.wav';path.write_bytes(prepared.wav_bytes)
                    start=perf_counter()
                    outputs=self._model.transcribe([str(path)],batch_size=1,logprobs=False,
                        language_id=self.language.value,num_workers=0,return_hypotheses=False)
                    elapsed=perf_counter()-start
                # Pinned fork's CTC path returns (best_texts, all_texts). Select only
                # the explicit best branch; never stringify hypotheses or guess a fallback.
                if isinstance(outputs,tuple) and len(outputs)==2 and all(isinstance(x,list) for x in outputs):
                    outputs=outputs[0]
                if not isinstance(outputs,list) or len(outputs)!=1 or not isinstance(outputs[0],str) or not outputs[0].strip():
                    raise AsrInferenceError('ASR returned empty or unsupported output; no transcript accepted')
                return AsrResult(outputs[0],load,elapsed,prepared.duration_seconds)
            except AsrInferenceError:raise
            except Exception as exc:raise AsrInferenceError('Local ASR inference failed; no transcript produced') from exc
