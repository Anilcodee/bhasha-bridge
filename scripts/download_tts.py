"""Explicit approved acquisition of local open VITS TTS snapshots (no automatic download)."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from bhasha_bridge.contracts import Language
from bhasha_bridge.providers.tts import MODEL_IDS


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved", action="store_true", required=True)
    parser.add_argument("--language", choices=["hi", "kn", "both"], default="both")
    parser.add_argument("--base-dir", type=Path, default=Path.home() / "bhasha-tts-models")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.error("Run this download inside the isolated Linux model environment.")

    from huggingface_hub import HfApi, snapshot_download

    targets = [Language.HINDI, Language.KANNADA] if args.language == "both" else [Language(args.language)]
    api = HfApi()
    results = []
    for lang in targets:
        repo_id, revision = MODEL_IDS[lang]
        info = api.model_info(repo_id, revision=revision, files_metadata=True)
        destination = (args.base_dir / lang.value).expanduser().resolve()
        destination.mkdir(parents=True, exist_ok=True)
        snapshot_download(
            repo_id=repo_id,
            revision=info.sha,
            local_dir=str(destination),
            allow_patterns=["*.json", "*.safetensors", "*.bin", "vocab*", "tokenizer*", "LICENSE*", "README.md"],
            max_workers=2,
        )
        files = []
        for path in sorted(destination.iterdir()):
            if path.is_file():
                with path.open("rb") as stream:
                    files.append({"name": path.name, "bytes": path.stat().st_size, "sha256": hashlib.file_digest(stream, "sha256").hexdigest()})
        results.append({
            "language": lang.value,
            "model_id": repo_id,
            "revision": info.sha,
            "license": info.card_data.get("license") if info.card_data is not None else None,
            "local_dir": str(destination),
            "files": files,
        })

    report = {"retrieved_at_utc": datetime.now(timezone.utc).isoformat(), "models": results}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
