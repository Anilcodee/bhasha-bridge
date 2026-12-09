from array import array
import io
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock,patch
import wave

from bhasha_bridge.audio import AudioValidationError,prepare_wav,read_wav
from bhasha_bridge.contracts import Language,SpeechRecognizer
from bhasha_bridge.evaluation.asr import error_rates,normalize,validate_manifest
from bhasha_bridge.providers.indicconformer import AsrInferenceError,AsrLoadingError,IndicConformerRecognizer


def tone(rate=16000,channels=1,width=2,seconds=.02):
    # Signal fixture only; contains no speech and is never used as transcription evidence.
    data=io.BytesIO()
    raw=bytearray()
    for i in range(int(rate*seconds)):
        value=int(50*math.sin(i*.1))
        for _ in range(channels):
            raw.extend(bytes([128+value]) if width==1 else int(value).to_bytes(width,'little',signed=True))
    with wave.open(data,'wb') as dst:
        dst.setnchannels(channels);dst.setsampwidth(width);dst.setframerate(rate);dst.writeframes(raw)
    return data.getvalue()


class AudioTests(unittest.TestCase):
    def test_mono_format(self):
        result=prepare_wav(tone())
        with wave.open(io.BytesIO(result.wav_bytes),'rb') as f:
            self.assertEqual((f.getnchannels(),f.getsampwidth(),f.getframerate()),(1,2,16000))

    def test_stereo_and_sample_widths(self):
        for width in (1,2,3,4):
            with self.subTest(width=width):
                p=prepare_wav(tone(channels=2,width=width))
                self.assertEqual(p.source_channels,2)
                with wave.open(io.BytesIO(p.wav_bytes),'rb') as f:self.assertEqual(f.getnchannels(),1)

    def test_invalid_empty_silent_truncated_and_excessive(self):
        silent=io.BytesIO()
        with wave.open(silent,'wb') as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(bytes(100))
        for bad in (b'',b'not wav',silent.getvalue(),tone()[:-4],tone(rate=4000),tone(seconds=.2)):
            with self.subTest(size=len(bad)),self.assertRaises(AudioValidationError):prepare_wav(bad,max_seconds=.1)

    def test_polyphase_ratio_and_nonfinite_failure(self):
        double=Mock(return_value=[.1]*320)
        prepare_wav(tone(rate=8000),_resample=double)
        self.assertEqual(double.call_args.args[1:],(2,1))
        with self.assertRaises(AudioValidationError):prepare_wav(tone(rate=8000),_resample=lambda *a:[float('nan')])
        with self.assertRaises(AudioValidationError):prepare_wav(tone(rate=8000),_resample=Mock(side_effect=RuntimeError('TEST FAILURE')))

    def test_local_file_rules(self):
        for path in (Path('missing.wav'),Path('sample.mp3')):
            with self.assertRaises(AudioValidationError):read_wav(path)


class AsrAdapterTests(unittest.TestCase):
    def test_adapter_import_and_flask_startup_never_load_asr(self):
        code='''
import importlib.abc,sys
from unittest.mock import patch
class NoAI(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in {'torch','nemo','torchaudio','scipy','huggingface_hub'}:
   raise AssertionError('Unexpected ASR runtime import')
sys.meta_path.insert(0,NoAI())
with patch('socket.socket.connect',side_effect=AssertionError('Unexpected network')):
 from bhasha_bridge import create_app
 from bhasha_bridge.providers.indicconformer import IndicConformerRecognizer
 from bhasha_bridge.contracts import Language
 from bhasha_bridge import transcribe
 assert not IndicConformerRecognizer(Language.KANNADA).loaded
 assert create_app({'TESTING':True,'MODEL_DIR':None}).test_client().get('/health').json['providers']['asr']=='unconfigured'
'''
        result=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_explicit_language_invalid_and_missing_provider(self):
        with self.assertRaises(ValueError):IndicConformerRecognizer('en')
        recognizer=IndicConformerRecognizer(Language.KANNADA)
        with self.assertRaises(ValueError):recognizer.transcribe(tone(),Language.HINDI,media_type='audio/wav')
        with self.assertRaises(ValueError):recognizer.transcribe(tone(),Language.KANNADA,media_type='audio/mp3')
        with self.assertRaises(AsrLoadingError):recognizer.transcribe(tone(),Language.KANNADA,media_type='audio/wav')

    def test_lazy_reuse_both_languages_unicode_and_cleanup(self):
        for language in (Language.HINDI,Language.KANNADA):
            with self.subTest(language=language),TemporaryDirectory() as temp:
                checkpoint=Path(temp)/'test.nemo';checkpoint.touch()
                model=Mock();model.transcribe.return_value=['EXPLICIT TEST DOUBLE ಕನ್ನಡ हिन्दी']
                loader=Mock(return_value=model)
                recognizer:SpeechRecognizer=IndicConformerRecognizer(language,checkpoint,_loader=loader)
                loader.assert_not_called()
                for _ in range(2):
                    output=recognizer.transcribe(tone(),language,media_type='audio/wav')
                    self.assertEqual(output,'EXPLICIT TEST DOUBLE ಕನ್ನಡ हिन्दी')
                    audio_path=model.transcribe.call_args.args[0][0]
                    self.assertFalse(Path(audio_path).exists())
                loader.assert_called_once()
                self.assertEqual(model.transcribe.call_args.kwargs['language_id'],language.value)
                self.assertEqual(model.transcribe.call_args.kwargs['batch_size'],1)

    def test_failures_never_return_transcripts(self):
        with TemporaryDirectory() as temp:
            cp=Path(temp)/'test.nemo';cp.touch()
            recognizer=IndicConformerRecognizer(Language.KANNADA,cp,_loader=Mock(side_effect=RuntimeError('test')))
            with self.assertRaises(AsrLoadingError):recognizer.transcribe(tone(),Language.KANNADA,media_type='audio/wav')
            model=Mock();recognizer=IndicConformerRecognizer(Language.KANNADA,cp,_loader=lambda _:model)
            for value in ([],[''],[None],('ambiguous','structure')):
                model.transcribe.return_value=value
                with self.assertRaises(AsrInferenceError):recognizer.transcribe(tone(),Language.KANNADA,media_type='audio/wav')

    def test_pinned_ctc_best_branch_and_malformed_output(self):
        with TemporaryDirectory() as temp:
            cp=Path(temp)/'test.nemo';cp.touch()
            model=Mock();model.transcribe.return_value=(['EXPLICIT TEST DOUBLE ಕನ್ನಡ'],['OTHER TEST DOUBLE'])
            recognizer=IndicConformerRecognizer(Language.KANNADA,cp,_loader=lambda _:model)
            self.assertEqual(recognizer.transcribe(tone(),Language.KANNADA,media_type='audio/wav'),'EXPLICIT TEST DOUBLE ಕನ್ನಡ')
            self.assertFalse(model.transcribe.call_args.kwargs['return_hypotheses'])
            self.assertEqual(model.transcribe.call_args.kwargs['num_workers'],0)
            for output in (([],['fallback']),([None],['fallback']),(['a','b'],[]),(['text'],None)):
                model.transcribe.return_value=output
                with self.assertRaises(AsrInferenceError):recognizer.transcribe(tone(),Language.KANNADA,media_type='audio/wav')

    def test_invalid_audio_does_not_load(self):
        loader=Mock();recognizer=IndicConformerRecognizer(Language.KANNADA,_loader=loader)
        with self.assertRaises(AudioValidationError):recognizer.transcribe(b'bad',Language.KANNADA,media_type='audio/wav')
        loader.assert_not_called()


class AsrMetricTests(unittest.TestCase):
    def test_manifest_rejects_pending_recording_kits_and_missing_evidence(self):
        valid={'id':'explicit_test_reference','language':'kn','reference':'EXPLICIT REFERENCE DOUBLE',
               'wav':'test-double.wav','reference_status':'verified','audio_provenance':'EXPLICIT TEST PROVENANCE',
               'license_or_consent':'EXPLICIT TEST PERMISSION'}
        validate_manifest([valid],'kn')
        for bad in ([],{},[valid,valid],[{**valid,'reference_status':'pending'}],[{**valid,'wav':None}],
                    [{**valid,'license_or_consent':''}],[{**valid,'language':'hi'}],['not a record']):
            with self.subTest(bad=bad),self.assertRaises(ValueError):validate_manifest(bad,'kn')

    def test_real_reference_required_and_identity(self):
        with self.assertRaises(ValueError):error_rates('', 'test')
        for text in ('मुझे बुखार नहीं है।','ನನಗೆ ಜ್ವರ ಇಲ್ಲ.'):
            self.assertEqual(error_rates(text,text)['wer'],0)
            self.assertEqual(error_rates(text,text)['cer'],0)

    def test_edits_and_unicode_marks(self):
        rates=error_rates('a b','a c d')
        self.assertEqual(rates['word_errors'],2);self.assertEqual(rates['wer'],1)
        self.assertEqual(normalize('  BP\n  500 mg '),'bp 500 mg')
        self.assertNotEqual(normalize('कि'),normalize('की'))
