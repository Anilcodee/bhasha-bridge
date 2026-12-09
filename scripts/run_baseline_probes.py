"""Execute real local-model probes and retain actual outputs/timings/Linux RSS.

This is a Stage 1 diagnostic, not a clinical benchmark or glossary adaptation.
"""

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import resource
import time

from bhasha_bridge.contracts import Direction, Language
from bhasha_bridge.providers.indictrans2 import IndicTrans2Config, IndicTrans2Translator


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--probes", type=Path, default=Path(__file__).resolve().parents[1] / "data/templates/baseline_probes.json")
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    if args.threads < 1:
        parser.error("--threads must be positive")
    import torch
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    provider = IndicTrans2Translator(IndicTrans2Config(model_dir=args.model_dir, trust_model_code=True))
    document = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Real local Stage 1 diagnostic; fictional/unverified probes, no gold references",
        "python": platform.python_version(),
        "packages": {name: version(name) for name in ("torch", "transformers", "IndicTransToolkit", "numpy", "sentencepiece")},
        "cpu_threads": args.threads,
        "interop_threads": 1,
        "peak_rss_scope": "Linux ru_maxrss for this process, includes libraries/model/activations; not total WSL or Windows memory",
        "results": [],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    failed = False
    for case in json.loads(args.probes.read_text(encoding="utf-8"))["cases"]:
        entry = dict(case)
        try:
            result = provider.translate_measured(case["text"], Direction(Language(case["source"]), Language(case["target"])))
            entry.update({"output": result.text, "load_seconds": result.load_seconds,
                          "inference_seconds": result.inference_seconds, "status": "generated"})
            entry["source_digit_strings"] = re.findall(r"\d+", case["text"])
            entry["output_digit_strings"] = re.findall(r"\d+", result.text)
            entry["digit_surface_match"] = entry["source_digit_strings"] == entry["output_digit_strings"]
            entry["review_status"] = "Unverified; word-form numbers and clinical semantics require human review"
        except Exception as exc:
            entry.update({"status": "error", "error_type": type(exc).__name__, "error": str(exc)})
            failed = True
            # A missing/broken model should be diagnosed once, not loaded for every probe.
            if not provider.loaded:
                document["results"].append(entry)
                break
        entry["process_peak_rss_mib_so_far"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        document["results"].append(entry)
        document["model"] = provider.model_info()
        args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(entry, ensure_ascii=False), flush=True)
    document["model"] = provider.model_info()
    document["total_probe_wall_seconds"] = time.perf_counter() - start
    document["process_peak_rss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"finished": True, "failed": failed, "results": len(document["results"]),
                      "process_peak_rss_mib": document["process_peak_rss_mib"]}), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
