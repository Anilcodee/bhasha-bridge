"""Explicit Linux-only, owner-private persistent Kannada ASR service. No weight acquisition."""
import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler
import json
import os
from pathlib import Path
import signal
import socket
import socketserver
import stat
from uuid import uuid4

from bhasha_bridge.audio import AudioValidationError
from bhasha_bridge.contracts import Language
from bhasha_bridge.providers.indicconformer import AsrLoadingError,IndicConformerRecognizer,MODEL_REVISIONS

MAX_AUDIO=20*1024*1024


def dispatch(recognizer,path,body,identity):
    """Testable protocol boundary, with sanitized errors and no utterance logging."""
    if path=='/health':
        return 200,dict(service='bhasha-asr',instance=identity,pid=os.getpid(),loaded=recognizer.loaded,
                        model_id=MODEL_REVISIONS[Language.KANNADA][0],language='kn',decoder='ctc')
    if path=='/shutdown':return 200,{'stopping':True}
    if path!='/transcribe':return 404,{'error':'not_found'}
    if not isinstance(body,bytes) or not 0<len(body)<=MAX_AUDIO:return 400,{'error':'invalid_audio_size'}
    try:
        result=recognizer.transcribe_measured(body)
        timing=asdict(result);text=timing.pop('text')
        return 200,dict(transcript=text,timing=timing,worker_instance=identity)
    except AudioValidationError:return 400,{'error':'invalid_audio'}
    except AsrLoadingError:return 503,{'error':'asr_unavailable'}
    except Exception:return 502,{'error':'asr_inference_failed'}


def run_worker(path,checkpoint):
    if os.name!='posix' or not hasattr(socketserver,'UnixStreamServer'):
        raise RuntimeError('Run the ASR worker inside WSL Linux')
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    parent=path.parent.stat()
    if parent.st_uid!=os.getuid() or stat.S_IMODE(parent.st_mode)&0o077:
        raise RuntimeError('Worker socket directory must be owner-only (chmod 700)')
    if path.exists() or path.is_symlink():
        current=path.lstat()
        if not stat.S_ISSOCK(current.st_mode) or current.st_uid!=os.getuid():
            raise RuntimeError('Refusing to replace a non-owned or non-socket path')
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as probe:
            probe.settimeout(.5)
            try:probe.connect(str(path))
            except ConnectionRefusedError:path.unlink()
            else:raise RuntimeError('ASR worker is already running; reuse it')
    recognizer=IndicConformerRecognizer(Language.KANNADA,Path(checkpoint))
    identity=uuid4().hex

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_args):pass
        def handle_request(self):
            self.connection.settimeout(8)
            body=b''
            if self.command=='POST' and self.path=='/transcribe':
                try:length=int(self.headers.get('Content-Length','0'))
                except ValueError:length=0
                if not 0<length<=MAX_AUDIO:
                    self.reply(400,{'error':'invalid_audio_size'});return
                if self.headers.get_content_type() not in ('audio/wav','audio/x-wav'):
                    self.reply(415,{'error':'wav_required'});return
                try:body=self.rfile.read(length)
                except (OSError,TimeoutError):return
                if len(body)!=length:self.reply(400,{'error':'truncated_body'});return
            if (self.command,self.path) not in (('GET','/health'),('POST','/shutdown'),('POST','/transcribe')):
                self.reply(404,{'error':'not_found'});return
            status,data=dispatch(recognizer,self.path,body,identity)
            self.reply(status,data)
            if self.path=='/shutdown':self.server.stopping=True
        do_GET=handle_request
        do_POST=handle_request
        def reply(self,status,data):
            raw=json.dumps(data,ensure_ascii=False).encode('utf-8')
            try:
                self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8')
                self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            except (BrokenPipeError,ConnectionResetError):pass

    old_mask=os.umask(0o077)
    try:server=socketserver.UnixStreamServer(str(path),Handler)
    finally:os.umask(old_mask)
    path.chmod(0o600)
    server.timeout=.5;server.stopping=False
    def stop(_signum,_frame):server.stopping=True
    previous={sig:signal.signal(sig,stop) for sig in (signal.SIGINT,signal.SIGTERM)}
    inode=path.stat().st_ino
    try:
        print(json.dumps({'service':'bhasha-asr','pid':os.getpid(),'socket':str(path),'loaded':False}),flush=True)
        while not server.stopping:server.handle_request()
    finally:
        server.server_close()
        if path.exists() and path.lstat().st_ino==inode:path.unlink()
        for sig,handler in previous.items():signal.signal(sig,handler)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--socket',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path,required=True)
    args=p.parse_args()
    if not args.checkpoint.is_file() or args.checkpoint.suffix!='.nemo':p.error('Existing local .nemo checkpoint required')
    run_worker(args.socket,args.checkpoint)


if __name__=='__main__':main()
