"""Real local HTTP workflow and simultaneous web+ASR RSS sampling; no human judgment."""
import argparse
import http.cookiejar
import json
from pathlib import Path
from threading import Event,Thread
from time import perf_counter
import urllib.request

from bhasha_bridge.evaluation.asr import error_rates,validate_manifest
from evaluate_speech_pipeline import memory_sample


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--web-pid',type=int,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():p.error('Choose a fresh evidence path')
    if b'bhasha_bridge:create_app' not in Path(f'/proc/{args.web_pid}/cmdline').read_bytes():p.error('PID must be the current Bhasha Flask process')
    opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def request(path,body=None,raw=False,method=None):
        headers={}
        if raw:headers={'Content-Type':'audio/wav','X-Audio-Permission':'confirmed','X-Audio-Kind':'licensed-public'}
        elif body is not None:body=json.dumps(body,ensure_ascii=False).encode();headers={'Content-Type':'application/json'}
        with opener.open(urllib.request.Request('http://127.0.0.1:5055'+path,data=body,headers=headers,method=method),timeout=150) as response:
            return json.load(response)
    before=request('/health');records=json.loads(args.manifest.read_text(encoding='utf-8'))
    validate_manifest(records,'kn')
    samples=[];stop=Event();pids=[args.web_pid,before['asr']['pid']]
    def monitor():
        while not stop.is_set():samples.append(memory_sample(pids));stop.wait(.1)
    thread=Thread(target=monitor,daemon=True);thread.start()
    report={'scope':'Real live Flask requests; confirmation is a programmatic test action, not native/clinical review',
            'before':before,'component_pids':pids,'results':[]}
    try:
        for record in records:
            path=Path(record['wav']);path=path if path.is_absolute() else args.manifest.parent/path
            start=perf_counter()
            turn=request('/api/speech/transcribe',path.read_bytes(),raw=True)
            recognition_wall=perf_counter()-start
            translated=request(f"/api/speech/{turn['turn_id']}/translate",{'text':turn['transcript'],'mode':'baseline','confirmed':True,'revision':0})
            elapsed=perf_counter()-start
            report['results'].append(dict(id=record['id'],reference=record['reference'],turn=translated,
                http_recognition_wall_seconds=recognition_wall,http_end_to_end_wall_seconds=elapsed,
                asr_errors=error_rates(record['reference'],turn['asr_transcript'])))
            request(f"/api/speech/{turn['turn_id']}",method='DELETE')
    finally:stop.set();thread.join()
    report.update(after=request('/health'),
        peak_sampled_combined_rss_mib=max(s['combined_rss_mib'] for s in samples),
        min_sampled_wsl_available_mib=min(s['wsl_available_mib'] for s in samples),
        wsl_total_mib=samples[0]['wsl_total_mib'],memory_samples=len(samples),
        memory_method='100 ms simultaneous /proc statm RSS sum of live Flask and ASR worker; shared pages counted twice, launcher/client excluded; MemAvailable includes all WSL processes',
        human_review_time='Excluded; explicit programmatic test confirmation, no clinical judgment',
        clinical_metrics={'critical_term_accuracy':None,'numeric_retention':None,'negation_retention':None,
                          'reason':'Healthcare audio and independently reviewed critical facts pending'})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('results','before','after')},indent=2))


if __name__=='__main__':main()
