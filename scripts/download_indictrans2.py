"""Explicitly approved, pinned download into the Linux filesystem; no tokens logged."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved", action="store_true", help="Confirm the user's explicit checkpoint-download approval")
    parser.add_argument("--destination", type=Path, default=Path.home() / "bhasha-models" / "indictrans2-320m-ffb7582")
    args = parser.parse_args()
    if not args.approved:
        parser.error("Explicit checkpoint-download approval is required; use --approved only after receiving it.")
    if sys.platform != "linux":
        parser.error("Run this download inside the isolated Linux model environment.")

    from huggingface_hub import HfApi, snapshot_download
    from bhasha_bridge.providers.indictrans2 import MODEL_ID, REFERENCE_REVISION

    destination = args.destination.expanduser().resolve()
    info = HfApi().model_info(MODEL_ID, revision=REFERENCE_REVISION, files_metadata=True)
    print(json.dumps({"model_id": MODEL_ID, "revision": info.sha, "destination": str(destination)}, indent=2), flush=True)
    snapshot_download(
        repo_id=MODEL_ID,
        revision=REFERENCE_REVISION,
        local_dir=str(destination),
        allow_patterns=["*.json", "*.py", "*.SRC", "*.TGT", "*.safetensors", "LICENSE", "README.md"],
        max_workers=2,
    )
    files = []
    weights_checksum = None
    for path in sorted(destination.iterdir()):
        if not path.is_file() or path.name == "bhasha_snapshot_manifest.json":
            continue
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        files.append({"name": path.name, "bytes": path.stat().st_size, "sha256": digest})
        if path.name == "model.safetensors":
            weights_checksum = digest
    expected = next(item.lfs.sha256 for item in info.siblings if item.rfilename == "model.safetensors")
    if weights_checksum != expected:
        raise RuntimeError("Downloaded safetensors checksum does not match the pinned Hub metadata.")
    manifest = {
        "model_id": MODEL_ID,
        "revision": info.sha,
        "license": info.card_data.get("license") if info.card_data is not None else None,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "weights_sha256_verified_against_hub": True,
        "files": files,
    }
    (destination / "bhasha_snapshot_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"download_complete": True, "total_file_bytes": sum(item["bytes"] for item in files),
                      "weights_sha256_verified": True}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
