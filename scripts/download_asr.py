"""Explicit approved acquisition of a pinned Hindi or Kannada ASR checkpoint."""
import argparse
import hashlib
import json
from pathlib import Path

from bhasha_bridge.contracts import Language
from bhasha_bridge.providers.indicconformer import MODEL_REVISIONS

FILENAMES = {
    Language.KANNADA: 'indicconformer_stt_kn_hybrid_rnnt_large.nemo',
    Language.HINDI: 'indicconformer_stt_hi_hybrid_rnnt_large.nemo',
}


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--language', choices=['kn', 'hi'], required=True)
    p.add_argument('--approved', action='store_true', required=True)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    args = p.parse_args()
    language = Language(args.language)
    model_id, revision = MODEL_REVISIONS[language]
    filename = FILENAMES[language]

    from huggingface_hub import HfApi, get_hf_file_metadata, hf_hub_download, hf_hub_url

    metadata = get_hf_file_metadata(hf_hub_url(model_id, filename, revision=revision), token=True)
    info = HfApi().model_info(model_id, revision=revision, files_metadata=True, token=True)
    remote = next(f for f in info.siblings if f.rfilename == filename)
    expected = remote.lfs.sha256
    print(json.dumps({'authenticated_access': 'permitted', 'language': args.language, 'revision': info.sha, 'bytes': metadata.size}), flush=True)
    args.directory.mkdir(parents=True, exist_ok=True)
    destination = args.directory / filename
    existing_valid = destination.is_file() and destination.stat().st_size == remote.size and digest(destination) == expected
    if not existing_valid:
        destination = Path(hf_hub_download(model_id, filename, revision=revision, local_dir=args.directory, token=True))
    actual = digest(destination)
    if actual != expected or destination.stat().st_size != remote.size:
        raise RuntimeError('Checkpoint size/hash verification failed')
    report = dict(
        language=args.language, model_id=model_id, revision=info.sha, filename=filename,
        bytes=remote.size, sha256=actual, authenticated_access='permitted',
        reused_verified_file=existing_valid, license=info.card_data.get('license'),
        local_path=str(destination),
    )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
