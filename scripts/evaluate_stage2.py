"""Paired real-model experiment; no fabricated references or clinical metric claims."""
import argparse
from collections import Counter, defaultdict
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import resource
import statistics
from time import perf_counter

from bhasha_bridge.contracts import Direction, Language
from bhasha_bridge.pipeline import TranslationPipeline
from bhasha_bridge.providers.indictrans2 import IndicTrans2Config, IndicTrans2Translator
from bhasha_bridge.safeguards import quantities


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    import torch
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    root=Path(__file__).resolve().parents[1]
    dataset_path=root/'data/evaluation/stage2.v1.json'
    data=json.loads(dataset_path.read_text(encoding='utf-8'))
    provider=IndicTrans2Translator(IndicTrans2Config(model_dir=args.model_dir,trust_model_code=True))
    pipeline=TranslationPipeline(provider)
    # Same model, settings and warmed process for both modes; order alternates by case.
    warmup=provider.translate_measured('यह एक परीक्षण है।',Direction(Language.HINDI,Language.KANNADA))
    doc=dict(dataset_sha256=hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
             glossary_sha256=hashlib.sha256((root/'src/bhasha_bridge/glossary/medical.v1.json').read_bytes()).hexdigest(),
             model=provider.model_info(),packages={n:version(n) for n in ('torch','transformers','IndicTransToolkit')},
             warmup=dict(output=warmup.text,load_seconds=warmup.load_seconds,inference_seconds=warmup.inference_seconds),
             methodology='Same inputs and single reused model, alternating arm order, four CPU threads; provisional alias/string proxies only',
             chrf_plus_plus=None,chrf_reason='No verified reference translations available',
             warning_precision=None,warning_false_positive_rate=None,review_reason='No manually/clinically adjudicated examples',results=[])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    for index,case in enumerate(data['cases']):
        direction=Direction(Language(case['source']),Language(case['target']))
        for mode in (('baseline','glossary') if index%2==0 else ('glossary','baseline')):
            start=perf_counter()
            try:
                result=pipeline.run(case['text'],direction,mode)
                present={m.concept for m in pipeline.glossary.match(result['translation'],case['target'])}
                expected=set(case['concepts'])
                qs=lambda text:Counter(x['value'] for x in quantities(text))
                codes={w['code'] for w in result['warnings']}
                metrics=dict(term_hits=len(expected & present),term_total=len(expected),
                             quantity_surface_consistent=qs(case['text'])==qs(result['translation']),
                             unit_surface_consistent=not any(c.startswith('unit_') for c in codes),
                             negation_surface_consistent='negation_mismatch' not in codes,
                             allergy_surface_consistent='allergy_mismatch' not in codes,
                             potential_omissions=len(expected-present),warning_count=len(result['warnings']))
                row=dict(id=case['id'],category=case['category'],source=case['source'],target=case['target'],input=case['text'],
                         mode=mode,result=result,metrics=metrics,wall_seconds=perf_counter()-start,
                         process_peak_rss_mib_so_far=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
            except Exception as exc:
                row=dict(id=case['id'],source=case['source'],mode=mode,error_type=type(exc).__name__,error=str(exc))
            doc['results'].append(row)
            args.output.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print(json.dumps({'id':case['id'],'mode':mode,'error':row.get('error_type'),'output':row.get('result',{}).get('translation')},ensure_ascii=False),flush=True)
    doc['process_peak_rss_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    groups=defaultdict(list)
    for r in doc['results']:
        if 'metrics' not in r:continue
        for group in ('all',r['source']+'->'+r['target'],'category:'+r['category']):groups[(group,r['mode'])].append(r)
    doc['summary']=[]
    for (group,mode),rs in sorted(groups.items()):
        total=sum(r['metrics']['term_total'] for r in rs);hits=sum(r['metrics']['term_hits'] for r in rs)
        summary=dict(group=group,mode=mode,n=len(rs),term_hits=hits,term_total=total,term_alias_recall=hits/total if total else None,
                     mean_pipeline_seconds=statistics.mean(r['result']['timing']['pipeline_seconds'] for r in rs))
        for key in ('quantity_surface_consistent','unit_surface_consistent','negation_surface_consistent','allergy_surface_consistent'):
            summary[key]=sum(r['metrics'][key] for r in rs)/len(rs)
        summary['potential_omissions']=sum(r['metrics']['potential_omissions'] for r in rs)
        summary['warning_count']=sum(r['metrics']['warning_count'] for r in rs)
        doc['summary'].append(summary)
    args.output.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Finished',len(doc['results']),'real translations',flush=True)

if __name__=='__main__':main()
