"""Local ASR CLI; actual execution requires separately approved weights and runtime."""
import argparse
from contextlib import redirect_stdout
from dataclasses import asdict
import json
from pathlib import Path
import sys

from bhasha_bridge.audio import AudioValidationError
from bhasha_bridge.contracts import Language
from bhasha_bridge.providers.indicconformer import AsrInferenceError,AsrLoadingError,IndicConformerRecognizer,MODEL_REVISIONS


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--language',choices=['kn','hi'],required=True)
    p.add_argument('--wav',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path,required=True)
    args=p.parse_args(argv)
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf-8')
    try:
        recognizer=IndicConformerRecognizer(Language(args.language),args.checkpoint)
        with redirect_stdout(sys.stderr):result=recognizer.transcribe_file(args.wav)
    except (ValueError,AudioValidationError) as exc:
        print(str(exc),file=sys.stderr);return 2
    except AsrLoadingError as exc:
        print(str(exc),file=sys.stderr);return 3
    except AsrInferenceError as exc:
        print(str(exc),file=sys.stderr);return 4
    info=asdict(result);info.pop('text')
    info.update(language=args.language,model_id=MODEL_REVISIONS[Language(args.language)][0],decoder='ctc',device='cpu')
    print(json.dumps(info),file=sys.stderr);print(result.text)
    return 0


if __name__=='__main__':raise SystemExit(main())
