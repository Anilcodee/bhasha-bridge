"""Explicitly opt-in real ASR only after approved weights AND licensed/consented audio."""
import os
import json
from pathlib import Path
import unittest

from bhasha_bridge.contracts import Language
from bhasha_bridge.providers.indicconformer import IndicConformerRecognizer
from bhasha_bridge.evaluation.asr import error_rates


@unittest.skipUnless(os.environ.get('BHASHA_RUN_ASR_INTEGRATION')=='1','Real ASR has not been explicitly opted in')
class RealAsrTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checkpoint=os.environ.get('BHASHA_ASR_CHECKPOINT')
        if not checkpoint:raise RuntimeError('Configure the approved local checkpoint')
        cls.recognizer=IndicConformerRecognizer(Language(os.environ.get('BHASHA_ASR_LANGUAGE','kn')),Path(checkpoint))

    def test_actual_local_audio(self):
        audio=os.environ.get('BHASHA_ASR_WAV')
        if not audio:raise RuntimeError('Configure actual licensed/consented WAV')
        result=self.recognizer.transcribe_file(Path(audio))
        self.assertTrue(result.text.strip())
        self.assertRegex(result.text,r'[\u0c80-\u0cff]' if self.recognizer.language==Language.KANNADA else r'[\u0900-\u097f]')
        print('Actual recognized text:',result.text)

    def test_publisher_reference_manifest_and_model_reuse(self):
        manifest=os.environ.get('BHASHA_ASR_MANIFEST')
        if not manifest:self.skipTest('Actual reference manifest not configured')
        records=json.loads(Path(manifest).read_text(encoding='utf-8'))
        self.assertGreater(len(records),0)
        for record in records:
            self.assertEqual(record['reference_status'],'verified')
            self.assertEqual(record['language'],self.recognizer.language.value)
            self.assertTrue(record['audio_provenance']);self.assertTrue(record['license_or_consent'])
            was_loaded=self.recognizer.loaded
            path=Path(record['wav'])
            if not path.is_absolute():path=Path(manifest).parent/path
            result=self.recognizer.transcribe_file(path)
            self.assertTrue(result.text.strip());self.assertGreater(result.inference_seconds,0)
            if was_loaded:self.assertEqual(result.load_seconds,0)
            rates=error_rates(record['reference'],result.text)
            self.assertGreater(rates['reference_characters'],0)
            print(json.dumps({'id':record['id'],'actual_transcript':result.text,'errors':rates},ensure_ascii=False))
