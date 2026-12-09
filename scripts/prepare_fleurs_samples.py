"""Retrieve three publisher-reference Kannada development clips from a bounded stream.

FLEURS (Google), CC BY 4.0: https://huggingface.co/datasets/google/fleurs.
No complete split/corpus download; no generated audio or invented reference text.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import tarfile
import urllib.request

from inspect_fleurs_archive import BoundedReader

FLEURS_URLS = {
    'kn': ('kn_in', 'https://storage.googleapis.com/xtreme_translations/FLEURS102/kn_in.tar.gz'),
    'hi': ('hi_in', 'https://storage.googleapis.com/xtreme_translations/FLEURS102/hi_in.tar.gz'),
}


def prepare_pcm(records, directory):
    # Publisher WAVs are float32; the application deliberately accepts integer PCM only.
    # Retain originals and record the explicit, deterministic offline conversion.
    import numpy as np
    from scipy.io import wavfile
    for record in records:
        if 'original_wav' in record:
            continue
        original = Path(record['wav'])
        rate, samples = wavfile.read(original)
        if rate != 16000 or samples.ndim != 1 or samples.dtype != np.float32 or not np.isfinite(samples).all():
            raise ValueError('Unexpected publisher sample format')
        pcm = np.rint(np.clip(samples, -1, 1) * 32767).astype('<i2')
        target = directory / (original.stem + '-pcm16.wav')
        wavfile.write(target, rate, pcm)
        record.update(original_wav=str(original), original_sha256=record.pop('sha256'),
                      wav=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                      preparation='float32 to PCM16: round(clip(x,-1,1)*32767); mono 16000 Hz unchanged',
                      audio_seconds=len(samples)/rate)
    return records


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--language', choices=['kn', 'hi'], default='kn')
    p.add_argument('--limit', type=int, default=3)
    args = p.parse_args()
    split_code, archive_url = FLEURS_URLS[args.language]
    manifest = args.directory / 'manifest.json'
    if manifest.exists():
        records = json.loads(manifest.read_text(encoding='utf-8'))
        prepare_pcm(records, args.directory)
        manifest.write_text(json.dumps(records, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        print('Existing audio reused; manifest:', manifest)
        return
    args.directory.mkdir(parents=True, exist_ok=True)
    references = {}
    records = []
    with urllib.request.urlopen(archive_url, timeout=60) as response:
        generation = response.headers.get('x-goog-generation')
        stream = BoundedReader(response)
        with tarfile.open(fileobj=stream, mode='r|gz') as archive:
            for member in archive:
                if member.name == f'{split_code}/dev.tsv':
                    text = archive.extractfile(member).read().decode('utf-8')
                    (args.directory / 'publisher-dev.tsv').write_text(text, encoding='utf-8')
                    rows = list(csv.reader(io.StringIO(text), delimiter='\t'))
                    print('Publisher first TSV record:', rows[0], flush=True)
                    references = {r[1]: r for r in rows}
                elif member.isfile() and member.name.startswith(f'{split_code}/audio/dev/') and member.name.endswith('.wav'):
                    row = references[Path(member.name).name]
                    audio = archive.extractfile(member).read()
                    path = args.directory / Path(member.name).name
                    path.write_bytes(audio)
                    records.append(dict(id=f'fleurs-{args.language}-dev-' + row[0], language=args.language, wav=str(path),
                        reference=row[3], raw_reference=row[2], reference_status='verified',
                        reference_verification='Exact publisher TSV transcription; no independent native/clinical adjudication',
                        audio_provenance=archive_url + '#' + member.name,
                        license_or_consent='Google FLEURS, CC BY 4.0; https://huggingface.co/datasets/google/fleurs',
                        sha256=hashlib.sha256(audio).hexdigest(), archive_generation=generation))
                    if len(records) == args.limit:
                        break
        print('compressed_bytes_read', stream.count, flush=True)
    if len(records) != args.limit:
        raise RuntimeError(f'{args.limit} actual audio/reference pairs were not obtained')
    prepare_pcm(records, args.directory)
    manifest.write_text(json.dumps(records, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(records, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
