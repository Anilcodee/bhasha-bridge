"""Real local ASR evaluation after approval. Requires actual, verified reference records."""
import argparse
from dataclasses import asdict
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import resource
import time

from bhasha_bridge.contracts import Language
from bhasha_bridge.evaluation.asr import error_rates
from bhasha_bridge.providers.indicconformer import IndicConformerRecognizer,MODEL_REVISIONS


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--language',choices=['kn','hi'],required=True)
    p.add_argument('--checkpoint',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():p.error('Choose a new output file; previous evidence is preserved')
    records=json.loads(args.manifest.read_text(encoding='utf-8'))
    if not isinstance(records,list) or not records:p.error('Provide actual audio/reference records; empty manifest is not an evaluation')
    seen=set()
    for r in records:
        if (not isinstance(r.get('id'),str) or r['id'] in seen or r.get('language')!=args.language or
            not isinstance(r.get('reference'),str) or not r['reference'].strip() or
            r.get('reference_status')!='verified' or not r.get('audio_provenance') or
            not r.get('license_or_consent')):
            p.error('Each unique record requires selected language, verified reference, provenance and license/consent')
        seen.add(r['id'])
    recognizer=IndicConformerRecognizer(Language(args.language),args.checkpoint)
    model_id,revision=MODEL_REVISIONS[Language(args.language)]
    report={'status':'real_inference_requested','language':args.language,'checkpoint':str(args.checkpoint),'results':[],
            'model_id':model_id,'model_revision':revision,'decoder':'ctc','device':'cpu',
            'python':platform.python_version(),'environment':{key:os.environ.get(key) for key in
                ('OMP_NUM_THREADS','MKL_NUM_THREADS','HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE')},
            'versions':{package:version(package) for package in ('torch','torchaudio','nemo_toolkit','numpy','scipy')},
            'manifest_sha256':hashlib.sha256(args.manifest.read_bytes()).hexdigest()}
    failures=False
    for r in records:
        path=Path(r['wav']);path=path if path.is_absolute() else args.manifest.parent/path
        try:
            if r.get('sha256') and hashlib.sha256(path.read_bytes()).hexdigest()!=r['sha256']:
                raise ValueError('Audio hash does not match manifest')
            start=time.perf_counter();result=recognizer.transcribe_file(path)
            row=dict(id=r['id'],reference=r['reference'],recognized=asdict(result),
                     errors=error_rates(r['reference'],result.text),turn_wall_seconds=time.perf_counter()-start,
                     provenance={key:r.get(key) for key in ('audio_provenance','license_or_consent','reference_verification','sha256','preparation')},
                     critical_information_review='pending; no clinical metric inferred from edit rates')
        except Exception as exc:
            failures=True;row=dict(id=r['id'],error_type=type(exc).__name__,error=str(exc))
            chain=[];cause=exc.__cause__
            while cause is not None:
                chain.append({'type':type(cause).__name__,'message':str(cause)})
                cause=cause.__cause__
            row['causes']=chain
        report['results'].append(row)
        if not recognizer.loaded and failures:break
    report['peak_process_rss_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    report['memory_scope']='Linux process ru_maxrss, not total WSL/host RAM'
    report['status']='incomplete_or_failed' if failures else 'real_inference_completed'
    scored=[r for r in report['results'] if 'errors' in r]
    word_den=sum(r['errors']['reference_words'] for r in scored)
    char_den=sum(r['errors']['reference_characters'] for r in scored)
    report['aggregate']={
        'scored_items':len(scored),'requested_items':len(records),
        'micro_wer':sum(r['errors']['word_errors'] for r in scored)/word_den if word_den else None,
        'micro_cer':sum(r['errors']['character_errors'] for r in scored)/char_den if char_den else None,
        'reference_words_scored':word_den,'reference_characters_scored':char_den,
        'critical_term_accuracy':None,'negation_retention':None,'numeric_retention':None,
        'clinical_metrics_reason':'Actual critical-fact reference annotations and review are not supplied',
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return 1 if failures else 0


if __name__=='__main__':raise SystemExit(main())
