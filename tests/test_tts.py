"""Model-free tests for the local TTS adapter and confirmation gate."""

from contextlib import nullcontext
import io
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
import wave

from bhasha_bridge.contracts import Language, SpeechSynthesizer, TtsInferenceError, TtsLoadingError
from bhasha_bridge.providers.tts import LocalVitsSynthesizer, TtsConfig, _TtsRuntime, _encode_pcm16_wav


class TtsAdapterTests(unittest.TestCase):
    def test_import_and_flask_startup_never_import_ai_for_tts(self):
        script = '''
import importlib.abc, sys
class NoAI(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'torch', 'transformers', 'huggingface_hub', 'scipy'}:
            raise AssertionError('Unexpected TTS AI import: ' + fullname)
sys.meta_path.insert(0, NoAI())
from bhasha_bridge import create_app
from bhasha_bridge.providers.tts import LocalVitsSynthesizer
assert not LocalVitsSynthesizer().loaded
client = create_app({'TESTING': True, 'TTS_DIR': '/explicit/missing'}).test_client()
health = client.get('/health').json
assert health['providers']['tts'] == 'configured'
assert health['inference_ready'] is False
'''
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_wav_encoding_and_error_guards(self):
        wav_bytes, duration = _encode_pcm16_wav([0.0, 0.5, -0.5, 1.0], 16000)
        self.assertAlmostEqual(duration, 4 / 16000)
        with wave.open(io.BytesIO(wav_bytes), "rb") as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()), (1, 2, 16000, 4))
        for bad in ([], [float("nan")]):
            with self.assertRaises(TtsInferenceError):
                _encode_pcm16_wav(bad, 16000)

    def test_lazy_load_swapping_and_explicit_failures(self):
        with TemporaryDirectory() as tmp:
            hi_dir, kn_dir = SimpleNamespace(), SimpleNamespace()
            del hi_dir, kn_dir
            from pathlib import Path
            hi_path, kn_path = Path(tmp) / "hi", Path(tmp) / "kn"
            hi_path.mkdir()
            kn_path.mkdir()
            calls = []

            def loader(directory, _device):
                calls.append(directory)
                torch = SimpleNamespace(inference_mode=Mock(side_effect=nullcontext))
                tokenizer = Mock(return_value={"input_ids": [1, 2]})
                model = Mock(return_value=SimpleNamespace(waveform=[[0.1, -0.2, 0.3]]))
                return _TtsRuntime(torch, tokenizer, model, 16000)

            synth: SpeechSynthesizer = LocalVitsSynthesizer(TtsConfig(hi_dir=hi_path, kn_dir=kn_path, max_loaded=1), _loader=loader)
            self.assertFalse(synth.loaded)
            res_hi = synth.synthesize_measured("नमस्ते", Language.HINDI)
            self.assertEqual(res_hi.audio.media_type, "audio/wav")
            self.assertEqual(len(calls), 1)
            # Reuses cached Hindi runtime.
            res_hi2 = synth.synthesize_measured("नमस्ते", Language.HINDI)
            self.assertEqual(res_hi2.load_seconds, 0.0)
            self.assertEqual(len(calls), 1)
            # Switching to Kannada evicts Hindi under max_loaded=1.
            res_kn = synth.synthesize_measured("ನಮಸ್ಕಾರ", Language.KANNADA)
            self.assertEqual(res_kn.audio.media_type, "audio/wav")
            self.assertEqual(len(calls), 2)
            self.assertEqual(list(synth._runtimes), [Language.KANNADA])

            unconfigured = LocalVitsSynthesizer(TtsConfig())
            with self.assertRaises(TtsLoadingError):
                unconfigured.synthesize("नमस्ते", Language.HINDI)
            with self.assertRaises(ValueError):
                synth.synthesize("   ", Language.HINDI)


if __name__ == "__main__":
    unittest.main()
