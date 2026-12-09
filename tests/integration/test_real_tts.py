"""Opt-in real local VITS TTS synthesis check. No downloads."""

import io
import os
from pathlib import Path
import unittest
import wave

from bhasha_bridge.contracts import Language
from bhasha_bridge.providers.tts import LocalVitsSynthesizer, TtsConfig


@unittest.skipUnless(os.environ.get("BHASHA_RUN_TTS_INTEGRATION") == "1", "Real TTS synthesis is explicitly opt-in")
class RealTtsTests(unittest.TestCase):
    def test_synthesize_both_languages(self):
        hi_dir = os.environ.get("BHASHA_TTS_HI_DIR")
        kn_dir = os.environ.get("BHASHA_TTS_KN_DIR")
        if not hi_dir and not kn_dir:
            raise RuntimeError("Set BHASHA_TTS_HI_DIR and/or BHASHA_TTS_KN_DIR")
        synth = LocalVitsSynthesizer(TtsConfig(
            hi_dir=Path(hi_dir) if hi_dir else None,
            kn_dir=Path(kn_dir) if kn_dir else None,
        ))
        for lang, text in ((Language.HINDI, "मुझे दो दिन से बुखार है।"), (Language.KANNADA, "ನನಗೆ ಎರಡು ದಿನಗಳಿಂದ ಜ್ವರ ಇದೆ.")):
            if lang == Language.HINDI and not hi_dir:
                continue
            if lang == Language.KANNADA and not kn_dir:
                continue
            res = synth.synthesize_measured(text, lang)
            self.assertGreater(len(res.audio.content), 44)
            with wave.open(io.BytesIO(res.audio.content), "rb") as w:
                self.assertEqual((w.getnchannels(), w.getsampwidth()), (1, 2))
                self.assertGreater(w.getnframes(), 0)


if __name__ == "__main__":
    unittest.main()
