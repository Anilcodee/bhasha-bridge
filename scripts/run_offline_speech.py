"""Explicit unreviewed offline research probe: local Kannada WAV -> ASR -> Hindi.

This benchmark is not the interactive workflow and does not claim human confirmation.
ASR exits before MT loads; later persistent execution is tested separately.
"""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

from bhasha_bridge.contracts import Direction,Language
from bhasha_bridge.pipeline import TranslationPipeline
from bhasha_bridge.providers.indictrans2 import IndicTrans2Config,IndicTrans2Translator


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--asr-python',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path,required=True)
    p.add_argument('--wav',type=Path,required=True)
    p.add_argument('--model-dir',type=Path,required=True)
    p.add_argument('--mode',choices=['baseline','glossary'],default='baseline')
    p.add_argument('--unreviewed-offline-benchmark',action='store_true',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():p.error('Choose a fresh evidence path')
    start=perf_counter()
    result=subprocess.run([str(args.asr_python),'-m','bhasha_bridge.transcribe','--language','kn',
        '--checkpoint',str(args.checkpoint),'--wav',str(args.wav)],capture_output=True,text=True,encoding='utf-8',timeout=150)
    if result.returncode:raise RuntimeError('ASR subprocess failed; no translation attempted')
    transcript=result.stdout.removesuffix('\n')
    if not transcript.strip():raise RuntimeError('Empty ASR output')
    asr_timing=json.loads(result.stderr.strip().splitlines()[-1])
    print('Actual ASR transcript:',transcript,flush=True)
    provider=IndicTrans2Translator(IndicTrans2Config(model_dir=args.model_dir,trust_model_code=True))
    translated=TranslationPipeline(provider).run(transcript,Direction(Language.KANNADA,Language.HINDI),args.mode)
    report=dict(status='real_offline_inference_completed',review_status='unreviewed_offline_technical_probe',
        wav=str(args.wav),asr_transcript=transcript,asr=asr_timing,translation=translated,
        end_to_end_wall_seconds=perf_counter()-start,
        process_architecture='Sequential isolated ASR subprocess exits before MT model loads')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Actual Hindi translation:',translated['translation'])


if __name__=='__main__':main()
