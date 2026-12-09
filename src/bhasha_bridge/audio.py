"""Bounded local PCM WAV validation and optional polyphase resampling; no recording."""
from array import array
from dataclasses import dataclass
import io
import math
from pathlib import Path
import sys
import wave


class AudioValidationError(ValueError):
    pass


@dataclass(frozen=True)
class PreparedAudio:
    wav_bytes: bytes
    source_rate: int
    source_channels: int
    duration_seconds: float
    sample_rate: int = 16000


def inspect_wav(data: bytes, *, max_seconds=30.0):
    """Validate container/bounds without SciPy or waveform conversion."""
    if not isinstance(data, bytes) or not data or len(data)>20*1024*1024:
        raise AudioValidationError('Provide a nonempty PCM WAV no larger than 20 MiB')
    try:
        with wave.open(io.BytesIO(data),'rb') as src:
            channels,width,rate,frames=src.getnchannels(),src.getsampwidth(),src.getframerate(),src.getnframes()
            if src.getcomptype()!='NONE' or width not in (1,2,3,4) or channels not in (1,2):
                raise AudioValidationError('Only uncompressed 8/16/24/32-bit mono/stereo PCM WAV is accepted')
            if not 8000<=rate<=96000 or frames<=0 or frames/rate>max_seconds:
                raise AudioValidationError('Audio must be nonempty, 8-96 kHz and at most 30 seconds')
            raw=src.readframes(frames)
            if len(raw)!=frames*channels*width:
                raise AudioValidationError('Truncated PCM audio')
    except (wave.Error, EOFError, OSError) as exc:
        raise AudioValidationError('Invalid or unsupported WAV container') from exc
    return channels,width,rate,frames,raw


def prepare_wav(data: bytes, *, max_seconds=30.0, _resample=None) -> PreparedAudio:
    channels,width,rate,frames,raw=inspect_wav(data,max_seconds=max_seconds)
    scale=float(2**(8*width-1))
    samples=[]
    for i in range(0,len(raw),channels*width):
        values=[]
        for channel in range(channels):
            start=i+channel*width
            value=raw[start]-128 if width==1 else int.from_bytes(raw[start:start+width],'little',signed=True)
            values.append(value/scale)
        samples.append(sum(values)/channels)
    if not any(value!=0 for value in samples):
        raise AudioValidationError('Silent audio has no transcription evidence')
    if rate!=16000:
        if _resample is None:
            try:
                from scipy.signal import resample_poly
            except ImportError as exc:
                raise AudioValidationError('Resampling needs scipy in the isolated ASR environment') from exc
            _resample=resample_poly
        divisor=math.gcd(rate,16000)
        try:
            samples=_resample(samples,16000//divisor,rate//divisor)
        except Exception as exc:
            raise AudioValidationError('Audio resampling failed; no ASR input produced') from exc
    if not all(math.isfinite(float(s)) for s in samples):
        raise AudioValidationError('Nonfinite resampled audio')
    pcm=array('h',(max(-32768,min(32767,round(float(s)*32768))) for s in samples))
    if sys.byteorder!='little':pcm.byteswap()
    result=io.BytesIO()
    with wave.open(result,'wb') as dst:
        dst.setnchannels(1);dst.setsampwidth(2);dst.setframerate(16000);dst.writeframes(pcm.tobytes())
    return PreparedAudio(result.getvalue(),rate,channels,frames/rate)


def read_wav(path: Path) -> PreparedAudio:
    path=Path(path)
    if path.suffix.lower()!='.wav':
        raise AudioValidationError('A local .wav file is required')
    try:
        if path.stat().st_size>20*1024*1024:
            raise AudioValidationError('WAV exceeds 20 MiB')
        return prepare_wav(path.read_bytes())
    except OSError as exc:
        raise AudioValidationError('Local WAV is unavailable') from exc
