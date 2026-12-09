"""Explicit approved acquisition of the one pinned Kannada checkpoint, never on import."""
import argparse
import hashlib
import json
from pathlib import Path

MODEL = 'ai4bharat/indicconformer_stt_kn_hybrid_ctc_rnnt_large'
REVISION = 'c42a17ebe0c461cb230664c2e46c42f381973a5b'
FILENAME = 'indicconformer_stt_kn_hybrid_rnnt_large.nemo'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--approved', action='store_true', required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    args = p.parse_args()
    from huggingface_hub import HfApi, get_hf_file_metadata, hf_hub_download, hf_hub_url
    # Successful authenticated HEAD is the gate. Never print tokens, headers or URLs with credentials.
    metadata = get_hf_file_metadata(hf_hub_url(MODEL, FILENAME, revision=REVISION), token=True)
    info = HfApi().model_info(MODEL, revision=REVISION, files_metadata=True, token=True)
    remote = next(f for f in info.siblings if f.rfilename == FILENAME)
    expected = remote.lfs.sha256
    print(json.dumps({'authenticated_access': 'permitted', 'revision': info.sha, 'bytes': metadata.size}), flush=True)
    args.directory.mkdir(parents=True, exist_ok=True)
    destination = args.directory / FILENAME
    existing_valid = destination.is_file() and destination.stat().st_size == remote.size and digest(destination) == expected
    if not existing_valid:
        destination = Path(hf_hub_download(MODEL, FILENAME, revision=REVISION, local_dir=args.directory, token=True))
    with destination.open('rb') as f:
        actual = hashlib.file_digest(f, 'sha256').hexdigest()
    if actual != expected or destination.stat().st_size != remote.size:
        raise RuntimeError('Checkpoint size/hash verification failed')
    report = dict(model_id=MODEL, revision=info.sha, filename=FILENAME, bytes=remote.size,
                  sha256=actual, authenticated_access='permitted', reused_verified_file=existing_valid,
                  license=info.card_data.get('license'), local_path=str(destination))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
