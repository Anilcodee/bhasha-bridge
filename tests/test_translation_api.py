"""HTTP/state checks with explicit model doubles, never downloaded weights."""

import subprocess
import sys
import unittest
from unittest.mock import Mock

from bhasha_bridge import create_app
from bhasha_bridge.contracts import (
    Direction, Language, ModelLoadingError, TranslationInferenceError, TranslationInputError,
)
from bhasha_bridge.providers.indictrans2 import TranslationResult


class TranslationDouble:
    def __init__(self):
        self.loaded = False
        self.calls = []
        self.error = None

    def translate_measured(self, text, direction):
        self.calls.append((text, direction))
        if self.error is not None:
            raise self.error
        first = not self.loaded
        self.loaded = True
        return TranslationResult("EXPLICIT TEST DOUBLE ಕನ್ನಡ हिन्दी", 2.0 if first else 0.0, 0.5)


class TranslationApiTests(unittest.TestCase):
    def setUp(self):
        self.provider = TranslationDouble()
        self.app = create_app({"TESTING": True, "MODEL_DIR": None, "TRANSLATOR": self.provider})
        self.client = self.app.test_client()

    def test_both_directions_unicode_and_single_provider_reuse(self):
        for source, target, text in (("hi", "kn", "मुझे बुखार नहीं है।"), ("kn", "hi", "ನನಗೆ ಜ್ವರ ಇಲ್ಲ.")):
            with self.subTest(source=source):
                response = self.client.post("/api/translate", json={"source": source, "target": target, "text": text})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json["translation"], "EXPLICIT TEST DOUBLE ಕನ್ನಡ हिन्दी")
                self.assertEqual(self.provider.calls[-1], (text, Direction(Language(source), Language(target))))
        self.assertIs(self.app.extensions["translator"], self.provider)
        self.assertEqual(response.json["timing"]["load_seconds"], 0.0)

    def test_health_distinguishes_configured_ready_and_full_speech(self):
        health = self.client.get("/health").json
        self.assertEqual(health["providers"]["mt"], "configured")
        self.assertFalse(health["translation_ready"])
        self.assertFalse(health["translation"]["loaded"])
        self.assertEqual(self.provider.calls, [])
        self.client.post("/api/translate", json={"source": "hi", "target": "kn", "text": "test"})
        health = self.client.get("/health").json
        self.assertEqual(health["providers"]["mt"], "ready")
        self.assertTrue(health["translation_ready"])
        self.assertTrue(health["translation"]["loaded"])
        self.assertFalse(health["inference_ready"])
        self.assertEqual(health["providers"]["asr"], "unconfigured")
        self.assertEqual(health["providers"]["tts"], "unconfigured")

    def test_bad_input_never_calls_provider(self):
        cases = (
            {"source": "en", "target": "kn", "text": "test"},
            {"source": "hi", "target": "hi", "text": "test"},
            {"source": "hi", "target": "kn", "text": " \t"},
            {"source": "hi", "target": "kn", "text": 10},
            {"source": "hi", "target": "kn", "text": "x" * 2001},
            {"source": [], "target": "kn", "text": "test"},
            {}, [], None,
        )
        for case in cases:
            with self.subTest(case=case):
                response = self.client.post("/api/translate", json=case)
                self.assertIn(response.status_code, (400, 415))
                self.assertIn("error", response.json)
        self.assertEqual(self.provider.calls, [])

    def test_bad_json_wrong_type_and_size_limit(self):
        for body, content_type, expected in (("{", "application/json", 400),
                                              ("test", "text/plain", 415),
                                              ("x" * 20000, "application/json", 413)):
            with self.subTest(expected=expected):
                response = self.client.post("/api/translate", data=body, content_type=content_type)
                self.assertEqual(response.status_code, expected)
                self.assertIn("error", response.json)
        self.assertEqual(self.provider.calls, [])

    def test_provider_errors_are_explicit_sanitized_and_recoverable(self):
        for error, status, code in ((ModelLoadingError("PRIVATE ERROR"), 503, "provider_unavailable"),
                                    (TranslationInferenceError("PRIVATE ERROR"), 502, "inference_failed"),
                                    (RuntimeError("PRIVATE ERROR"), 502, "inference_failed")):
            with self.subTest(error=error):
                self.provider.error = error
                response = self.client.post("/api/translate", json={"source": "hi", "target": "kn", "text": "PRIVATE INPUT"})
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json["error"]["code"], code)
                self.assertNotIn("PRIVATE", response.get_data(as_text=True))
                self.assertNotIn("translation", response.json)
                self.assertFalse(self.client.get("/health").json["translation_ready"])
                self.provider.error = None
                self.assertEqual(self.client.post("/api/translate", json={"source": "hi", "target": "kn", "text": "test"}).status_code, 200)
                self.assertTrue(self.client.get("/health").json["translation_ready"])

    def test_token_limit_is_input_error_not_provider_failure(self):
        self.provider.error = TranslationInputError("TEST TOKEN LIMIT")
        response = self.client.post("/api/translate", json={"source": "hi", "target": "kn", "text": "test"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], "input_limit")

    def test_protocol_only_translator_is_supported(self):
        provider = Mock(spec=["translate"])
        provider.translate.return_value = "EXPLICIT TEST DOUBLE"
        client = create_app({"TESTING": True, "MODEL_DIR": None, "TRANSLATOR": provider}).test_client()
        self.assertEqual(client.post("/api/translate", json={"source": "hi", "target": "kn", "text": "test"}).json["translation"], "EXPLICIT TEST DOUBLE")

    def test_default_without_configuration_returns_503_and_stays_unconfigured(self):
        client = create_app({"TESTING": True, "MODEL_DIR": None}).test_client()
        response = client.post("/api/translate", json={"source": "hi", "target": "kn", "text": "test"})
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("translation", response.json)
        self.assertEqual(client.get("/health").json["providers"]["mt"], "unconfigured")

    def test_configured_ui_keeps_speech_buttons_disabled(self):
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn('id="translate-button"', html)
        for name in ("Record turn", "Confirm text", "Play translation"):
            self.assertIn(f'disabled>{name}</button>', html)
        self.assertIn("translation.js", html)
        with self.client.get("/static/translation.js") as response:
            self.assertEqual(response.status_code, 200)

    def test_configured_factory_does_not_import_ai_load_or_download(self):
        script = '''
import importlib.abc, sys
from unittest.mock import patch
class NoAI(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'torch','transformers','IndicTransToolkit','huggingface_hub'}:
            raise AssertionError('Unexpected AI import: '+fullname)
sys.meta_path.insert(0, NoAI())
with patch('socket.socket.connect', side_effect=AssertionError('Unexpected network access')):
    from bhasha_bridge import create_app
    app=create_app({'TESTING':True,'MODEL_DIR':'/missing/local/snapshot','TRUST_MODEL_CODE':True})
    assert not app.extensions['translator'].loaded
    client=app.test_client()
    assert client.get('/').status_code==200
    assert client.get('/health').json['providers']['mt']=='configured'
    assert client.post('/api/translate',json={'source':'hi','target':'hi','text':'test'}).status_code==400
    assert not app.extensions['translator'].loaded
'''
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
