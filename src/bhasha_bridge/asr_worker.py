"""Explicit Linux-only, owner-private persistent Hindi/Kannada ASR service. No weight acquisition."""
import argparse
from dataclasses import asdict
import gc
from http.server import BaseHTTPRequestHandler
import json
import os
from pathlib import Path
import signal
import socket
import socketserver
import stat
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from bhasha_bridge.audio import AudioValidationError
from bhasha_bridge.contracts import Language
from bhasha_bridge.providers.indicconformer import AsrLoadingError, IndicConformerRecognizer, MODEL_REVISIONS

MAX_AUDIO = 20 * 1024 * 1024


class SwappableAsrManager:
    """Keep at most one local IndicConformer model loaded at a time to fit CPU RAM."""

    def __init__(self, checkpoints: dict[Language, Path], *, _factory=IndicConformerRecognizer):
        if not checkpoints:
            raise ValueError('At least one local ASR checkpoint is required')
        self.checkpoints = {Language(lang): Path(path) for lang, path in checkpoints.items()}
        self._factory = _factory
        self._active_lang: Language | None = None
        self._active: IndicConformerRecognizer | None = None

    @property
    def loaded(self) -> bool:
        return self._active is not None and self._active.loaded

    @property
    def active_language(self) -> str | None:
        return self._active_lang.value if self._active_lang is not None else None

    @property
    def languages(self) -> list[str]:
        return sorted(lang.value for lang in self.checkpoints)

    def transcribe_measured(self, audio: bytes, language: Language = Language.KANNADA):
        language = Language(language)
        if language not in self.checkpoints:
            raise KeyError(language.value)
        if self._active is not None and self._active_lang != language:
            self._active = None
            self._active_lang = None
            gc.collect()
        if self._active is None:
            self._active = self._factory(language, self.checkpoints[language])
            self._active_lang = language
        return self._active.transcribe_measured(audio)


def dispatch(recognizer, path, body, identity, language=Language.KANNADA):
    """Testable protocol boundary, with sanitized errors and no utterance logging."""
    split = urlsplit(path)
    route = split.path
    query = parse_qs(split.query)
    if 'lang' in query:
        try:
            language = Language(query['lang'][0])
        except ValueError:
            return 400, {'error': 'invalid_language'}

    if route == '/health':
        if isinstance(recognizer, SwappableAsrManager):
            langs = recognizer.languages
            active = recognizer.active_language
            primary = active or (langs[0] if len(langs) == 1 else None)
            return 200, dict(
                service='bhasha-asr', instance=identity, pid=os.getpid(), loaded=recognizer.loaded,
                languages=langs, active_language=active, language=primary,
                model_id=MODEL_REVISIONS[Language(primary)][0] if primary else None,
                models={lang.value: MODEL_REVISIONS[lang][0] for lang in recognizer.checkpoints},
                decoder='ctc',
            )
        return 200, dict(
            service='bhasha-asr', instance=identity, pid=os.getpid(), loaded=recognizer.loaded,
            languages=['kn'], active_language='kn' if recognizer.loaded else None,
            model_id=MODEL_REVISIONS[Language.KANNADA][0], language='kn', decoder='ctc',
        )
    if route == '/shutdown':
        return 200, {'stopping': True}
    if route != '/transcribe':
        return 404, {'error': 'not_found'}
    if not isinstance(body, bytes) or not 0 < len(body) <= MAX_AUDIO:
        return 400, {'error': 'invalid_audio_size'}
    try:
        if isinstance(recognizer, SwappableAsrManager):
            if language not in recognizer.checkpoints:
                return 400, {'error': 'language_not_configured'}
            result = recognizer.transcribe_measured(body, language)
        else:
            configured = getattr(recognizer, 'language', Language.KANNADA)
            if isinstance(configured, Language) and language != configured:
                return 400, {'error': 'language_not_configured'}
            result = recognizer.transcribe_measured(body)
        timing = asdict(result)
        text = timing.pop('text')
        return 200, dict(transcript=text, language=language.value, timing=timing, worker_instance=identity)
    except KeyError:
        return 400, {'error': 'language_not_configured'}
    except AudioValidationError:
        return 400, {'error': 'invalid_audio'}
    except AsrLoadingError:
        return 503, {'error': 'asr_unavailable'}
    except Exception:
        return 502, {'error': 'asr_inference_failed'}


def run_worker(path, checkpoint=None, *, checkpoints=None):
    if os.name != 'posix' or not hasattr(socketserver, 'UnixStreamServer'):
        raise RuntimeError('Run the ASR worker inside WSL Linux')
    if checkpoints is None:
        if checkpoint is None:
            raise ValueError('At least one local .nemo checkpoint is required')
        checkpoints = {Language.KANNADA: Path(checkpoint)}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    parent = path.parent.stat()
    if parent.st_uid != os.getuid() or stat.S_IMODE(parent.st_mode) & 0o077:
        raise RuntimeError('Worker socket directory must be owner-only (chmod 700)')
    if path.exists() or path.is_symlink():
        current = path.lstat()
        if not stat.S_ISSOCK(current.st_mode) or current.st_uid != os.getuid():
            raise RuntimeError('Refusing to replace a non-owned or non-socket path')
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as probe:
            probe.settimeout(.5)
            try:
                probe.connect(str(path))
            except ConnectionRefusedError:
                path.unlink()
            else:
                raise RuntimeError('ASR worker is already running; reuse it')
    recognizer = SwappableAsrManager(checkpoints)
    identity = uuid4().hex

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def handle_request(self):
            self.connection.settimeout(8)
            route = urlsplit(self.path).path
            body = b''
            if self.command == 'POST' and route == '/transcribe':
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                except ValueError:
                    length = 0
                if not 0 < length <= MAX_AUDIO:
                    self.reply(400, {'error': 'invalid_audio_size'})
                    return
                if self.headers.get_content_type() not in ('audio/wav', 'audio/x-wav'):
                    self.reply(415, {'error': 'wav_required'})
                    return
                try:
                    body = self.rfile.read(length)
                except (OSError, TimeoutError):
                    return
                if len(body) != length:
                    self.reply(400, {'error': 'truncated_body'})
                    return
            if (self.command, route) not in (('GET', '/health'), ('POST', '/shutdown'), ('POST', '/transcribe')):
                self.reply(404, {'error': 'not_found'})
                return
            status, data = dispatch(recognizer, self.path, body, identity)
            self.reply(status, data)
            if route == '/shutdown':
                self.server.stopping = True

        do_GET = handle_request
        do_POST = handle_request

        def reply(self, status, data):
            raw = json.dumps(data, ensure_ascii=False).encode('utf-8')
            try:
                self.send_response(status)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass

    old_mask = os.umask(0o077)
    try:
        server = socketserver.UnixStreamServer(str(path), Handler)
    finally:
        os.umask(old_mask)
    path.chmod(0o600)
    server.timeout = .5
    server.stopping = False

    def stop(_signum, _frame):
        server.stopping = True

    previous = {sig: signal.signal(sig, stop) for sig in (signal.SIGINT, signal.SIGTERM)}
    inode = path.stat().st_ino
    try:
        print(json.dumps({'service': 'bhasha-asr', 'pid': os.getpid(), 'socket': str(path), 'languages': recognizer.languages, 'loaded': False}), flush=True)
        while not server.stopping:
            server.handle_request()
    finally:
        server.server_close()
        if path.exists() and path.lstat().st_ino == inode:
            path.unlink()
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--socket', type=Path, required=True)
    p.add_argument('--checkpoint', type=Path, help='Kannada .nemo checkpoint (legacy alias for --kn-checkpoint)')
    p.add_argument('--kn-checkpoint', type=Path, help='Kannada .nemo checkpoint')
    p.add_argument('--hi-checkpoint', type=Path, help='Hindi .nemo checkpoint')
    args = p.parse_args()
    checkpoints = {}
    kn = args.kn_checkpoint or args.checkpoint
    if kn is not None:
        if not kn.is_file() or kn.suffix != '.nemo':
            p.error('Existing local Kannada .nemo checkpoint required')
        checkpoints[Language.KANNADA] = kn
    if args.hi_checkpoint is not None:
        if not args.hi_checkpoint.is_file() or args.hi_checkpoint.suffix != '.nemo':
            p.error('Existing local Hindi .nemo checkpoint required')
        checkpoints[Language.HINDI] = args.hi_checkpoint
    if not checkpoints:
        p.error('Provide at least one local .nemo checkpoint (--kn-checkpoint/--checkpoint or --hi-checkpoint)')
    run_worker(args.socket, checkpoints=checkpoints)


if __name__ == '__main__':
    main()
