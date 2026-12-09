"""Run with python -m bhasha_bridge.translate; no model downloads are performed."""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import sys

from bhasha_bridge.contracts import (
    Direction,
    Language,
    ProviderUnavailableError,
    TranslationInferenceError,
)
from bhasha_bridge.providers.indictrans2 import IndicTrans2Config, IndicTrans2Translator


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Local-only IndicTrans2 Hindi/Kannada text baseline")
    parser.add_argument("--source", choices=("hi", "kn"), required=True)
    parser.add_argument("--target", choices=("hi", "kn"), required=True)
    text_args = parser.add_mutually_exclusive_group(required=True)
    text_args.add_argument("--text", help="Unicode text to translate")
    text_args.add_argument("--text-file", type=Path, help="UTF-8 input file")
    parser.add_argument("--model-dir", type=Path, default=os.environ.get("BHASHA_MODEL_DIR"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--trust-model-code", action="store_true", help="Allow reviewed local IndicTrans2 custom Python code")
    args = parser.parse_args(argv)
    try:
        direction = Direction(Language(args.source), Language(args.target))
        text = args.text_file.read_text(encoding="utf-8-sig") if args.text_file else args.text
        provider = IndicTrans2Translator(IndicTrans2Config(
            model_dir=args.model_dir, device=args.device, trust_model_code=args.trust_model_code
        ))
        # Some optional upstream libraries write progress to stdout. Reserve stdout for text.
        with redirect_stdout(sys.stderr):
            result = provider.translate_measured(text, direction)
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except ProviderUnavailableError as exc:
        print(f"Provider unavailable: {exc}", file=sys.stderr)
        return 3
    except TranslationInferenceError as exc:
        print(f"Inference error: {exc}", file=sys.stderr)
        return 4

    print(json.dumps({
        **provider.model_info(),
        "source": args.source,
        "target": args.target,
        "load_seconds": result.load_seconds,
        "inference_seconds": result.inference_seconds,
        "timing_scope": "preprocess/tokenize/generate/decode/postprocess; excludes lazy load",
    }, ensure_ascii=False), file=sys.stderr)
    print(result.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
