"""Paired control vs. proposed cascade evaluation CLI (R03, R08). No fabricated references."""

import argparse
import json
from pathlib import Path

from bhasha_bridge.asr_client import AsrWorkerClient
from bhasha_bridge.contracts import Language
from bhasha_bridge.evaluation.cascade import evaluate_manifest
from bhasha_bridge.pipeline import TranslationPipeline
from bhasha_bridge.providers.indicconformer import AsrResult, IndicConformerRecognizer
from bhasha_bridge.providers.indictrans2 import IndicTrans2Config, IndicTrans2Translator


class _WorkerFileAsrAdapter:
    """Adapt AsrWorkerClient for evaluate_manifest inside the bhasha-model environment."""

    def __init__(self, client: AsrWorkerClient, language: Language) -> None:
        self.client = client
        self.language = language

    def transcribe_file(self, path: Path) -> AsrResult:
        res = self.client.recognize(Path(path).read_bytes(), language=self.language)
        t = res.get("timing", {})
        return AsrResult(
            text=res["transcript"],
            load_seconds=float(t.get("load_seconds", 0.0)),
            inference_seconds=float(t.get("inference_seconds", 0.0)),
            audio_seconds=float(t.get("audio_seconds", 0.0)),
            preprocessing_seconds=float(t.get("preprocessing_seconds", 0.0)),
        )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--language", choices=["kn", "hi"], required=True)
    p.add_argument("--manifest", type=Path, required=True)
    asr_source = p.add_mutually_exclusive_group(required=True)
    asr_source.add_argument("--asr-checkpoint", type=Path)
    asr_source.add_argument("--asr-socket", type=Path)
    p.add_argument("--model-dir", type=Path, required=True)
    p.add_argument("--glossary", type=Path, default=None)
    p.add_argument("--tts-dir", type=Path, default=None)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error("Choose a new output file; previous evidence is preserved")

    records = json.loads(args.manifest.read_text(encoding="utf-8"))
    lang = Language(args.language)
    asr = (_WorkerFileAsrAdapter(AsrWorkerClient(args.asr_socket), lang)
           if args.asr_socket is not None
           else IndicConformerRecognizer(lang, args.asr_checkpoint))
    mt = IndicTrans2Translator(IndicTrans2Config(model_dir=args.model_dir, trust_model_code=True))
    pipeline = TranslationPipeline(mt, args.glossary)
    tts = None
    if args.tts_dir is not None:
        from bhasha_bridge.providers.tts import LocalVitsSynthesizer, TtsConfig
        target = Language.HINDI if lang == Language.KANNADA else Language.KANNADA
        cfg = TtsConfig(
            hi_dir=args.tts_dir / "hi" if target == Language.HINDI else None,
            kn_dir=args.tts_dir / "kn" if target == Language.KANNADA else None,
        )
        tts = LocalVitsSynthesizer(cfg)

    report = evaluate_manifest(records, lang, asr, pipeline, tts_provider=tts, manifest_dir=args.manifest.parent)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["aggregate"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
