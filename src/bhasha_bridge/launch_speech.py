"""Own local development child processes; reuse an existing owner-private ASR worker."""
import argparse
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

from bhasha_bridge.asr_client import AsrWorkerClient,WorkerUnavailable


def stop_child(process,grace=15):
    if process is None or process.poll() is not None:return
    process.terminate()
    try:process.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        process.kill();process.wait(timeout=5)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--asr-python',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path,help='Kannada .nemo checkpoint (legacy alias for --kn-checkpoint)')
    p.add_argument('--kn-checkpoint',type=Path,help='Kannada .nemo checkpoint')
    p.add_argument('--hi-checkpoint',type=Path,help='Optional Hindi .nemo checkpoint')
    p.add_argument('--socket',type=Path,required=True)
    p.add_argument('--port',type=int,default=5055)
    args=p.parse_args()
    if os.name!='posix':p.error('Run this launcher inside WSL')
    kn=args.kn_checkpoint or args.checkpoint
    hi=args.hi_checkpoint
    if not args.asr_python.is_file() or (kn is None and hi is None):
        p.error('Existing ASR Python and at least one checkpoint required')
    if kn is not None and not kn.is_file():p.error('Configured Kannada checkpoint is missing')
    if hi is not None and not hi.is_file():p.error('Configured Hindi checkpoint is missing')
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1',args.port))==0:p.error('The local port is already in use. Stop the previous Bhasha server before launching another.')
    worker=None;web=None
    def interrupted(_sig,_frame):raise KeyboardInterrupt
    previous=signal.signal(signal.SIGTERM,interrupted)
    env=os.environ.copy();env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',WANDB_MODE='disabled',
                                   OMP_NUM_THREADS='4',MKL_NUM_THREADS='4',BHASHA_ASR_SOCKET=str(args.socket))
    expected_langs=sorted(([ 'kn' ] if kn else []) + ([ 'hi' ] if hi else []))
    try:
        client=AsrWorkerClient(args.socket)
        try:
            existing=client.health()
            existing_langs=existing.get('languages') or ([existing['language']] if existing.get('language') else [])
            if existing.get('service')!='bhasha-asr' or not set(expected_langs).issubset(existing_langs):
                raise RuntimeError('Unexpected worker on configured socket')
            print('Reusing the existing local ASR worker.',flush=True)
        except WorkerUnavailable:
            cmd=[str(args.asr_python),'-m','bhasha_bridge.asr_worker','--socket',str(args.socket)]
            if kn is not None:cmd.extend(['--kn-checkpoint',str(kn)])
            if hi is not None:cmd.extend(['--hi-checkpoint',str(hi)])
            worker=subprocess.Popen(cmd,env=env)
            for _ in range(100):
                if worker.poll() is not None:raise RuntimeError('ASR worker startup failed; inspect its console error')
                try:client.health();break
                except WorkerUnavailable:time.sleep(.1)
            else:raise RuntimeError('ASR worker startup timed out')
        web=subprocess.Popen([sys.executable,'-m','flask','--app','bhasha_bridge:create_app','run',
                              '--host','127.0.0.1','--port',str(args.port),'--no-reload'],env=env)
        while web.poll() is None:
            if worker is not None and worker.poll() is not None:raise RuntimeError('Owned ASR worker exited; stopping the application')
            time.sleep(.2)
        return web.returncode
    except KeyboardInterrupt:return 0
    finally:
        stop_child(web)
        # Leave a worker that pre-existed this launcher alone; only stop owned children.
        stop_child(worker)
        signal.signal(signal.SIGTERM,previous)


if __name__=='__main__':raise SystemExit(main())
