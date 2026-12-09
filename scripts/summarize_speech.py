"""Render saved real Stage 3B results without model/network access or new judgments."""
import argparse
import json
from pathlib import Path


def summarize(report):
    rows=report['results']
    live='http_end_to_end_wall_seconds' in rows[0]
    lines=['# Recorded Stage 3B speech-to-Hindi results','',
        'Real pretrained outputs from licensed Google FLEURS Kannada audio. All translations remain unreviewed; explicit confirmation actions in these runs were programmatic technical tests, not native/clinical judgments. Human review time is excluded.','',
        '| Clip | Mode | Audio s | Preprocess s | ASR load s | ASR inference s | MT load s | MT inference s | Processing wall s |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in rows:
        turn=row['turn'];a=turn['timing'];t=turn['translation']['timing']
        wall=row['http_end_to_end_wall_seconds' if live else 'end_to_end_wall_seconds']
        lines.append(f"| {row['id']} | {turn['translation']['mode']} | {a['audio_seconds']:.2f} | {a['preprocessing_seconds']:.3f} | {a['load_seconds']:.3f} | {a['inference_seconds']:.3f} | {t['load_seconds']:.3f} | {t['inference_seconds']:.3f} | {wall:.3f} |")
    unique={row['id']:row['asr_errors'] for row in rows}
    words=sum(r['reference_words'] for r in unique.values());chars=sum(r['reference_characters'] for r in unique.values())
    lines.extend(['',f"{len(rows)} technical turns, {len(unique)} distinct clips. ASR micro WER {sum(r['word_errors'] for r in unique.values())/words:.2%}; CER {sum(r['character_errors'] for r in unique.values())/chars:.2%}. Repeated modes are not additional independent clips.",'',
        f"Peak sampled combined process RSS: {report['peak_sampled_combined_rss_mib']:.2f} MiB.",
        f"Minimum sampled WSL available RAM: {report['min_sampled_wsl_available_mib']:.2f} MiB of {report['wsl_total_mib']:.2f} MiB.",'',
        report['memory_method'],'','Clinical-term, numeric and negation accuracy: pending suitable consented recordings and independent annotations.'])
    for row in rows:
        turn=row['turn']
        lines.extend(['',f"## {row['id']} — {turn['translation']['mode']}",'','Actual ASR transcript:','','```text',turn['asr_transcript'],'```','',
            'Confirmed test input (unreviewed):','','```text',turn['transcript'],'```','',
            'Actual Hindi model translation:','','```text',turn['translation']['translation'],'```','',
            'Structured warnings:','','```json',json.dumps(turn['translation']['warnings'],ensure_ascii=False,indent=2),'```'])
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():p.error('Choose a new evidence file')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(summarize(json.loads(args.report.read_text(encoding='utf-8'))),encoding='utf-8')


if __name__=='__main__':main()
