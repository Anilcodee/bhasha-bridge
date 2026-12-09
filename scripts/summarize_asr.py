"""Reproduce a compact Markdown summary from saved actual ASR evaluation evidence."""
import argparse
import json
from pathlib import Path


def summarize(report):
    rows=report['results'];scored=[row for row in rows if 'recognized' in row]
    a=report['aggregate']
    lang_label={'hi':'Hindi','kn':'Kannada'}.get(report.get('language','kn'),report.get('language','kn'))
    lines=[f'# Recorded {lang_label} CPU CTC evaluation', '',
           f"Status: `{report['status']}`. Scored {a['scored_items']}/{a['requested_items']} clips.", '',
           '| Clip | Audio (s) | Load (s) | Inference (s) | WER | CER |',
           '| --- | ---: | ---: | ---: | ---: | ---: |']
    for row in scored:
        r,e=row['recognized'],row['errors']
        lines.append(f"| {row['id']} | {r['audio_seconds']:.2f} | {r['load_seconds']:.3f} | {r['inference_seconds']:.3f} | {e['wer']:.2%} | {e['cer']:.2%} |")
    for row in rows:
        if 'error' in row:lines.extend(['',f"Failure {row['id']}: {row['error_type']}: {row['error']}"])
    if scored:
        seconds=sum(row['recognized']['inference_seconds'] for row in scored)
        duration=sum(row['recognized']['audio_seconds'] for row in scored)
        lines.extend(['', f"Micro WER: {a['micro_wer']:.2%}; micro CER: {a['micro_cer']:.2%}.",
            f"Mean inference: {seconds/len(scored):.3f} s; aggregate inference/audio ratio: {seconds/duration:.3f}."])
    lines.extend(['',f"Peak process RSS: {report['peak_process_rss_mib']:.2f} MiB (Linux ru_maxrss).", '',
        'NFC + casefold + whitespace collapse; punctuation/digits/combining marks retained. CER excludes whitespace and counts code points.', '',
        'Publisher reference transcripts; no independent native adjudication. Tiny general-domain development sample, not a clinical or held-out benchmark.'])
    for row in scored:
        lines.extend(['',f"## {row['id']}",'','Reference:','', '```text',row['reference'],'```','',
                      'Actual model output (including leading whitespace):','', '```text',row['recognized']['text'],'```'])
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():p.error('Choose a new file; existing evidence is preserved')
    text=summarize(json.loads(args.report.read_text(encoding='utf-8')))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(text,encoding='utf-8')


if __name__=='__main__':main()
