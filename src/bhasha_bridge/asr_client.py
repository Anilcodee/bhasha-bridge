"""Small local HTTP-over-Unix-socket client; imports no AI dependencies."""
import http.client
import json
from pathlib import Path
import socket

from bhasha_bridge.audio import AudioValidationError
from bhasha_bridge.contracts import ProviderUnavailableError


class WorkerUnavailable(ProviderUnavailableError):
    pass


class WorkerInferenceError(RuntimeError):
    pass


class _UnixConnection(http.client.HTTPConnection):
    def __init__(self,path,timeout):
        super().__init__('localhost',timeout=timeout)
        self.path=str(path)

    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


class AsrWorkerClient:
    def __init__(self,path,*,timeout=120,connection_factory=_UnixConnection):
        self.path=Path(path);self.timeout=timeout;self._factory=connection_factory

    def _request(self,method,path,body=None,*,timeout=None):
        connection=self._factory(self.path,self.timeout if timeout is None else timeout)
        try:
            connection.request(method,path,body=body,headers={'Content-Type':'audio/wav'} if body is not None else {})
            response=connection.getresponse()
            raw=response.read(65537)
            if len(raw)>65536:raise WorkerUnavailable('ASR worker sent an oversized response')
            try:data=json.loads(raw)
            except (ValueError,UnicodeError) as exc:raise WorkerUnavailable('Invalid ASR worker response') from exc
            if not isinstance(data,dict):raise WorkerUnavailable('Invalid ASR worker response')
            if response.status==400:raise AudioValidationError('Invalid WAV: use non-silent PCM, 8–96 kHz, mono/stereo, at most 30 seconds')
            if response.status==503:raise WorkerUnavailable('Local ASR runtime could not load; inspect the worker setup')
            if response.status!=200:raise WorkerInferenceError('Local ASR worker could not transcribe this audio')
            return data
        except (OSError,TimeoutError,http.client.HTTPException) as exc:
            raise WorkerUnavailable('ASR worker is unavailable or timed out; start/check the local worker') from exc
        finally:connection.close()

    def recognize(self,audio):
        if not isinstance(audio,bytes) or not 0<len(audio)<=20*1024*1024:
            raise AudioValidationError('Provide a WAV no larger than 20 MiB')
        result=self._request('POST','/transcribe',audio)
        if not isinstance(result.get('transcript'),str) or not result['transcript'].strip() or not isinstance(result.get('timing'),dict):
            raise WorkerInferenceError('ASR worker returned no usable transcript')
        return result

    def health(self):return self._request('GET','/health',timeout=.5)

    def shutdown(self):return self._request('POST','/shutdown')
