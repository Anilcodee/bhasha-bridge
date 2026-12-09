"""Opt-in real persistent ASR/MT evaluation. Programmatic confirmation is a test action."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
from threading import Event,Thread
from time import perf_counter

from bhasha_bridge.asr_client import AsrWorkerClient
from bhasha_bridge.evaluation.asr import error_rates,validate_manifest
from bhasha_bridge.pipeline import TranslationPipeline
from bhasha_bridge.providers.indictrans2 import IndicTrans2Config,IndicTrans2Translator
from bhasha_bridge.speech import SpeechTurns


def rss(pid):
    try:return int(Path(f'/proc/{pid}/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')/1048576
    except (OSError,IndexError,ValueError):return 0.


def memory_sample(pids):
    fields={line.split(':')[0]:int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemTotal:','MemAvailable:'))}
    return {'combined_rss_mib':sum(rss(pid) for pid in pids),
            'wsl_used_including_reclaim_estimate_mib':(fields['MemTotal']-fields['MemAvailable'])/1024,
            'wsl_available_mib':fields['MemAvailable']/1024,'wsl_total_mib':fields['MemTotal']/1024}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--socket',type=Path,required=True)
    p.add_argument('--model-dir',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():p.error('Choose a new evidence path')
    records=json.loads(args.manifest.read_text(encoding='utf-8'))
    validate_manifest(records,'kn')
    worker=AsrWorkerClient(args.socket);before=worker.health()
    provider=IndicTrans2Translator(IndicTrans2Config(model_dir=args.model_dir,trust_model_code=True))
    service=SpeechTurns(worker,TranslationPipeline(provider))
    pids=[os.getpid(),before['pid']];samples=[];stop=Event()
    def monitor():
        while not stop.is_set():samples.append(memory_sample(pids));stop.wait(.1)
    thread=Thread(target=monitor,daemon=True);thread.start()
    report={'worker_before':before,'confirmation':'Programmatic integration test only; no native/clinical review',
        'manifest_sha256':hashlib.sha256(args.manifest.read_bytes()).hexdigest(),'results':[]}
    try:
        for mode in ('baseline','glossary'):
            for record in records:
                audio=Path(record['wav']);audio=audio if audio.is_absolute() else args.manifest.parent/audio
                if record.get('sha256') and hashlib.sha256(audio.read_bytes()).hexdigest()!=record['sha256']:raise ValueError('WAV hash mismatch')
                start=perf_counter();turn=service.recognize(audio.read_bytes(),'offline-evaluation')
                # Explicit API action exercises the confirmation boundary, not a human judgment.
                turn=service.translate(turn['turn_id'],'offline-evaluation',text=turn['transcript'],
                                       mode=mode,confirmed=True,revision=turn['revision'])
                report['results'].append(dict(id=record['id'],mode=mode,reference=record['reference'],
                    turn=turn,end_to_end_wall_seconds=perf_counter()-start,
                    asr_errors=error_rates(record['reference'],turn['asr_transcript'])))
                service.discard(turn['turn_id'],'offline-evaluation')
    finally:
        stop.set();thread.join()
    report.update(worker_after=worker.health(),model_info=provider.model_info(),
        process_self_peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        peak_sampled_combined_rss_mib=max(s['combined_rss_mib'] for s in samples),
        min_sampled_wsl_available_mib=min(s['wsl_available_mib'] for s in samples),
        max_sampled_wsl_used_mib=max(s['wsl_used_including_reclaim_estimate_mib'] for s in samples),
        wsl_total_mib=samples[0]['wsl_total_mib'],memory_samples=len(samples),
        memory_method='100 ms simultaneous /proc statm RSS sum of worker + evaluator (shared pages counted twice); /proc MemTotal-MemAvailable separately',
        clinical_metrics={'critical_term_accuracy':None,'numeric_retention':None,'negation_retention':None,
                          'reason':'No suitable consented healthcare audio/reviewed critical-fact references yet'})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('results','model_info')},indent=2))


if __name__=='__main__':main()
