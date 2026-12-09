"""Verify real launcher ownership/shutdown with lazy workers, without loading weights."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import urllib.request

from bhasha_bridge.asr_client import AsrWorkerClient,WorkerUnavailable
from bhasha_bridge.launch_speech import stop_child


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--asr-python',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():p.error('Choose a new report path')
    report={'model_inference':False,'port':5056,'cases':[]}
    for reuse in (False,True):
        with TemporaryDirectory(prefix='bhasha-lifecycle-') as directory:
            sock=Path(directory)/'asr.sock';launcher=None;worker=None
            try:
                if reuse:
                    worker=subprocess.Popen([str(args.asr_python),'-m','bhasha_bridge.asr_worker','--socket',str(sock),'--checkpoint',str(args.checkpoint)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                command=[sys.executable,'-m','bhasha_bridge.launch_speech','--asr-python',str(args.asr_python),
                         '--checkpoint',str(args.checkpoint),'--socket',str(sock),'--port','5056']
                if reuse:
                    for _ in range(100):
                        try:AsrWorkerClient(sock).health();break
                        except WorkerUnavailable:time.sleep(.05)
                    else:raise RuntimeError('Pre-existing test worker failed to start')
                launcher=subprocess.Popen(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                for _ in range(150):
                    try:
                        with urllib.request.urlopen('http://127.0.0.1:5056/health',timeout=.5) as response:health=json.load(response)
                        break
                    except OSError:
                        if launcher.poll() is not None:raise RuntimeError('Test launcher exited before health')
                        time.sleep(.05)
                else:raise RuntimeError('Test launcher health timed out')
                assert not health['asr']['loaded'] and not health['translation']['loaded']
                pid=health['asr']['pid'];identity=health['asr']['instance']
                stop_child(launcher,grace=10)
                if reuse:
                    assert worker.poll() is None
                    assert AsrWorkerClient(sock).health()['instance']==identity
                    AsrWorkerClient(sock).shutdown();worker.wait(timeout=5)
                else:assert not Path(f'/proc/{pid}').exists()
                assert not sock.exists()
                report['cases'].append({'preexisting_worker':reuse,'startup_health':health,
                    'shutdown_only_owned_children':True,'final_socket_removed':True,'no_model_loaded':True})
            finally:stop_child(launcher);stop_child(worker)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Owned and reused worker lifecycle checks passed; no weights loaded.')


if __name__=='__main__':main()
