"""Verify the isolated Linux runtime without downloading or loading a checkpoint.

Optional access checks use metadata/HEAD only. Never prints a credential.
"""

import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-access", action="store_true", help="Check gated config metadata, never weights")
    parser.add_argument("--output", type=Path, help="Save a credential-free JSON report")
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    from IndicTransToolkit.processor import IndicProcessor
    from bhasha_bridge import create_app
    from bhasha_bridge.providers.indictrans2 import MODEL_ID, REFERENCE_REVISION

    packages = (
        "torch", "transformers", "IndicTransToolkit", "numpy", "sentencepiece",
        "huggingface-hub", "tokenizers", "safetensors", "Flask",
    )
    assert torch.tensor([1.0, 2.0], device="cpu").sum().item() == 3.0
    checks = []
    for text, source, target in (
        ("यह एक परीक्षण है।", "hin_Deva", "kan_Knda"),
        ("ಇದು ಒಂದು ಪರೀಕ್ಷೆ.", "kan_Knda", "hin_Deva"),
    ):
        processor = IndicProcessor(inference=True)
        prepared = processor.preprocess_batch([text], src_lang=source, tgt_lang=target)
        assert len(prepared) == 1 and isinstance(prepared[0], str) and prepared[0]
        checks.append({"source": source, "target": target, "preprocessing": "passed"})

    health = create_app({"TESTING": True}).test_client().get("/health").json
    assert health["inference_ready"] is False
    report = {
        "python": platform.python_version(),
        "executable": sys.executable,
        "base_prefix": sys.base_prefix,
        "platform": platform.platform(),
        "logical_cpus": os.cpu_count(),
        "packages": {name: version(name) for name in packages},
        "cpu_tensor_check": "passed",
        "cuda_available": torch.cuda.is_available(),
        "cuda_build": torch.version.cuda,
        "transformers_auto_classes_imported": bool(AutoTokenizer and AutoModelForSeq2SeqLM),
        "processor_checks": checks,
        "flask_health": health,
        "model_id": MODEL_ID,
        "reference_revision": REFERENCE_REVISION,
        "checkpoint_loaded": False,
        "checkpoint_downloaded_by_this_check": False,
    }
    if Path("/proc/meminfo").exists():
        memory_kib = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            key, value = line.split(":", 1)
            if key in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree"):
                memory_kib[key] = int(value.split()[0])
        report["memory_kib_at_check"] = memory_kib
    if args.check_access:
        from huggingface_hub import get_hf_file_metadata, get_token, hf_hub_url
        from huggingface_hub.errors import HfHubHTTPError
        from huggingface_hub.constants import HF_HOME
        report["hf_home"] = HF_HOME
        report["hf_credentials_available"] = bool(get_token())
        try:
            get_hf_file_metadata(hf_hub_url(MODEL_ID, "config.json", revision=REFERENCE_REVISION))
            report["gated_config_metadata_access"] = "permitted"
        except HfHubHTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            report["gated_config_metadata_access"] = "not permitted"
            report["gated_config_http_status"] = status

    serialized = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
    print(serialized, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
