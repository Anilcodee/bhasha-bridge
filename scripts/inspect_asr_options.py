"""Read official metadata/access headers only. Never downloads ASR weights or tokens."""
import argparse
import json
from pathlib import Path
import urllib.request


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    from huggingface_hub import HfApi, get_hf_file_metadata, hf_hub_url
    from huggingface_hub.errors import HfHubHTTPError
    api=HfApi()
    report={'checkpoint_downloaded':False,'models':[]}
    for name in ('indicconformer_stt_kn_hybrid_ctc_rnnt_large','indicconformer_stt_hi_hybrid_ctc_rnnt_large','indic-conformer-600m-multilingual'):
        model_id='ai4bharat/'+name
        info=api.model_info(model_id,files_metadata=True)
        row=dict(model_id=model_id,revision=info.sha,gated=info.gated,
                 license=info.card_data.get('license') if info.card_data else None,
                 files=[{'name':f.rfilename,'bytes':f.size} for f in info.siblings])
        check_file=next((f.rfilename for f in info.siblings if f.rfilename.endswith('.nemo')),'config.json')
        try:
            get_hf_file_metadata(hf_hub_url(model_id,check_file,revision=info.sha))
            row['authenticated_file_metadata_access']='permitted'
        except HfHubHTTPError as exc:
            row['authenticated_file_metadata_access']='not permitted'
            row['http_status']=exc.response.status_code if exc.response is not None else None
        report['models'].append(row)
    with urllib.request.urlopen('https://api.github.com/repos/AI4Bharat/NeMo/commits/nemo-v2',timeout=30) as r:
        report['nemo_fork_revision']=json.load(r)['sha']
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checkpoint_downloaded':False,'nemo_fork_revision':report['nemo_fork_revision'],
        'models':[{k:v for k,v in row.items() if k!='files'} | {
            'listed_file_bytes':sum(f['bytes'] or 0 for f in row['files']),
            'file_count':len(row['files'])} for row in report['models']]},indent=2))


if __name__=='__main__':main()
