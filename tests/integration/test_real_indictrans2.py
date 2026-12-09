"""Opt-in, local-only real inference. Not included in default unittest discovery.

These are fictional/unverified input probes, not clinical evaluation references.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from bhasha_bridge import create_app
from bhasha_bridge.contracts import Direction, Language
from bhasha_bridge.providers.indictrans2 import IndicTrans2Config, IndicTrans2Translator


@unittest.skipUnless(os.environ.get("BHASHA_RUN_MODEL_INTEGRATION") == "1", "Real model integration is explicitly opt-in")
class RealIndicTrans2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model_dir = os.environ.get("BHASHA_MODEL_DIR")
        if not model_dir or os.environ.get("BHASHA_TRUST_MODEL_CODE") != "1":
            raise RuntimeError("Set BHASHA_MODEL_DIR and BHASHA_TRUST_MODEL_CODE=1 for the approved local snapshot")
        cls.provider = IndicTrans2Translator(IndicTrans2Config(
            model_dir=Path(model_dir), device=os.environ.get("BHASHA_MODEL_DEVICE", "cpu"), trust_model_code=True
        ))

    def test_real_inference_in_both_directions(self):
        probes = (
            (Direction(Language.HINDI, Language.KANNADA), "मुझे दो दिन से बुखार है।", r"[\u0c80-\u0cff]"),
            (Direction(Language.KANNADA, Language.HINDI), "ಇದು ಒಂದು ಪರೀಕ್ಷೆ.", r"[\u0900-\u097f]"),
        )
        for direction, text, target_script in probes:
            with self.subTest(direction=direction):
                result = self.provider.translate_measured(text, direction)
                self.assertTrue(result.text.strip())
                self.assertNotEqual(result.text, text)
                self.assertRegex(result.text, target_script)
                print(json.dumps({
                    **self.provider.model_info(), "source": direction.source.value, "target": direction.target.value,
                    "output": result.text, "load_seconds": result.load_seconds,
                    "inference_seconds": result.inference_seconds,
                }, ensure_ascii=False))

    def test_real_flask_provider_in_both_directions_and_reuse(self):
        app = create_app({"TESTING": True, "TRANSLATOR": self.provider, "MODEL_DIR": None})
        client = app.test_client()
        self.assertFalse(client.get("/health").json["translation_ready"])
        for source, target, text in (("hi", "kn", "मुझे बुखार नहीं है।"), ("kn", "hi", "ನನಗೆ ಜ್ವರ ಇಲ್ಲ.")):
            with self.subTest(source=source):
                response = client.post("/api/translate", json={"source": source, "target": target, "text": text})
                self.assertEqual(response.status_code, 200, response.json)
                self.assertTrue(response.json["translation"].strip())
                self.assertNotEqual(response.json["translation"], text)
                print(json.dumps({"real_flask_response": response.json}, ensure_ascii=False))
        self.assertEqual(response.json["timing"]["load_seconds"], 0.0)
        self.assertIs(app.extensions["translator"], self.provider)
        health = client.get("/health").json
        self.assertTrue(health["translation_ready"])
        self.assertFalse(health["inference_ready"])

    def test_real_cli_translation_and_separate_metadata(self):
        result = subprocess.run([
            sys.executable, "-m", "bhasha_bridge.translate", "--source", "hi", "--target", "kn",
            "--text", "आज मौसम अच्छा है।", "--model-dir", os.environ["BHASHA_MODEL_DIR"], "--trust-model-code",
        ], capture_output=True, text=True, encoding="utf-8", timeout=180)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"[\u0c80-\u0cff]")
        metadata = json.loads(result.stderr.strip().splitlines()[-1])
        self.assertIn("inference_seconds", metadata)
        self.assertGreater(metadata["load_seconds"], 0)
        print(json.dumps({"real_cli_output": result.stdout.strip(), "metadata": metadata}, ensure_ascii=False))

    def test_real_glossary_mode_with_shared_provider_and_warnings(self):
        app=create_app({"TESTING":True,"TRANSLATOR":self.provider,"MODEL_DIR":None})
        client=app.test_client()
        for mode in ('baseline','glossary'):
            r=client.post('/api/translate',json={'source':'kn','target':'hi','text':'ನನಗೆ ಇಂದು fever ಮತ್ತು cough ಇದೆ.','mode':mode})
            self.assertEqual(r.status_code,200,r.json)
            self.assertEqual(r.json['mode'],mode)
            self.assertTrue(r.json['requires_human_review'])
            self.assertIn('warnings',r.json)
            self.assertRegex(r.json['translation'],r'[\u0900-\u097f]')
        self.assertEqual(r.json['timing']['load_seconds'],0.)
        self.assertIs(app.extensions['translation_pipeline'].provider,self.provider)


if __name__ == "__main__":
    unittest.main()
