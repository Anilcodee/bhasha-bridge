"""Flask speech contract tests with explicit test doubles only."""
import unittest
from unittest.mock import Mock,patch

from bhasha_bridge import create_app
from bhasha_bridge.asr_client import WorkerLanguageError, WorkerUnavailable
from bhasha_bridge.contracts import Language, ProviderUnavailableError, SynthesizedAudio
from test_asr import tone

HEADERS={'Content-Type':'audio/wav','X-Audio-Permission':'confirmed','X-Audio-Kind':'licensed-public'}


class SpeechApiTests(unittest.TestCase):
    def setUp(self):
        self.asr=Mock();self.asr.recognize.return_value={'transcript':'EXPLICIT TEST DOUBLE ಕನ್ನಡ','timing':{'inference_seconds':.1,'load_seconds':0}}
        self.asr.health.return_value={'loaded':True,'language':'kn'}
        self.mt=Mock();self.mt.loaded=False
        self.mt.translate_measured=None
        self.mt.translate.return_value='EXPLICIT TEST DOUBLE हिन्दी'
        self.app=create_app({'TESTING':True,'MODEL_DIR':None,'TRANSLATOR':self.mt,'ASR_PROVIDER':self.asr,'SECRET_KEY':'explicit-unit-test-key'})
        self.client=self.app.test_client()

    def recognize(self):
        response=self.client.post('/api/speech/transcribe',data=tone(),headers=HEADERS)
        self.assertEqual(response.status_code,200,response.json)
        self.assertEqual(response.headers['Cache-Control'],'no-store')
        return response.json

    def test_transcription_never_translates_and_confirmation_is_required(self):
        turn=self.recognize();self.mt.translate.assert_not_called()
        path=f"/api/speech/{turn['turn_id']}/translate"
        for value in (None,False,'true',1):
            response=self.client.post(path,json={'text':'test','revision':0,'confirmed':value})
            self.assertEqual(response.status_code,400)
        self.mt.translate.assert_not_called()
        response=self.client.post(path,json={'text':'EXPLICIT CORRECTED ಕನ್ನಡ','revision':0,'confirmed':True,'mode':'glossary'})
        self.assertEqual(response.status_code,200,response.json)
        self.assertEqual(response.json['asr_transcript'],turn['asr_transcript'])
        self.assertEqual(response.json['translation']['mode'],'glossary')
        self.assertEqual(response.json['state'],'awaiting_translation_review')

    def test_permissions_origins_types_and_invalid_wav_never_reach_worker(self):
        for headers,data,status in [({'Content-Type':'audio/wav'},tone(),400),
              ({**HEADERS,'Origin':'https://unrelated.example'},tone(),403),
              ({**HEADERS,'Content-Type':'audio/webm'},tone(),415),(HEADERS,b'bad',400)]:
            with self.subTest(status=status):self.assertEqual(self.client.post('/api/speech/transcribe',data=data,headers=headers).status_code,status)
        self.asr.recognize.assert_not_called()

    def test_audio_limit_is_separate_from_existing_json_limit(self):
        response=self.client.post('/api/speech/transcribe',data=tone(seconds=1.1),headers=HEADERS)
        self.assertEqual(response.status_code,200)
        response=self.client.post('/api/speech/transcribe',data=b'x'*(20*1024*1024+1),headers=HEADERS)
        self.assertEqual(response.status_code,413)
        response=self.client.post('/api/translate',json={'text':'x'*17000})
        self.assertEqual(response.status_code,413)

    def test_owner_cookies_stale_revision_review_and_discard(self):
        turn=self.recognize();base=f"/api/speech/{turn['turn_id']}"
        other=self.app.test_client()
        self.assertEqual(other.delete(base).status_code,409)
        translated=self.client.post(base+'/translate',json={'text':turn['transcript'],'confirmed':True,'revision':0}).json
        response=self.client.post(base+'/review',json={'text':'EXPLICIT HUMAN EDIT DOUBLE','confirmed':True,'revision':1})
        self.assertEqual(response.status_code,200,response.json)
        self.assertEqual(response.json['translation'],translated['translation'])
        self.assertEqual(self.client.post(base+'/review',json={'text':'stale','confirmed':True,'revision':1}).status_code,409)
        self.assertEqual(self.client.post(base+'/invalidate',json={'revision':2,'scope':'transcript'}).json['translation'],None)
        self.assertEqual(self.client.delete(base).status_code,200)
        self.assertEqual(self.client.delete(base).status_code,409)

    def test_worker_failure_and_health_do_not_claim_full_speech(self):
        self.asr.recognize.side_effect=WorkerUnavailable('SENSITIVE TEST ERROR')
        response=self.client.post('/api/speech/transcribe',data=tone(),headers=HEADERS)
        self.assertEqual(response.status_code,503)
        self.assertNotIn('SENSITIVE',response.get_data(as_text=True))
        self.asr.health.side_effect=WorkerUnavailable('TEST')
        health=self.client.get('/health').json
        self.assertEqual(health['providers']['asr'],'unavailable_or_busy')
        self.assertFalse(health['inference_ready']);self.assertFalse(health['speech_text_ready'])

    def test_unconfigured_speech_does_not_break_text_or_load_models(self):
        client=create_app({'TESTING':True,'MODEL_DIR':None,'TRANSLATOR':self.mt,'ASR_SOCKET':None}).test_client()
        self.assertEqual(client.post('/api/speech/transcribe',data=tone(),headers=HEADERS).status_code,503)
        self.assertEqual(client.post('/api/translate',json={'text':'EXPLICIT TEST DOUBLE','source':'kn','target':'hi'}).status_code,200)
        self.assertNotIn('speech.js',client.get('/').get_data(as_text=True))

    def test_configured_page_discloses_gates_and_speech_assets(self):
        html=self.client.get('/').get_data(as_text=True)
        self.assertIn('Confirm Kannada transcript and translate to Hindi',html)
        self.assertIn('not automatically saved',html)
        self.assertIn('speech.js',html)
        for path in ('/static/speech.js','/static/pcm-capture.js'):
            with self.client.get(path) as response:self.assertEqual(response.status_code,200)

    def test_configured_socket_startup_never_contacts_or_loads_worker(self):
        with patch('bhasha_bridge.asr_client.AsrWorkerClient._request',side_effect=AssertionError('Unexpected startup RPC')):
            app=create_app({'TESTING':True,'MODEL_DIR':None,'TRANSLATOR':self.mt,'ASR_SOCKET':'/explicit-test-missing.sock'})
            self.assertEqual(app.test_client().get('/').status_code,200)

    def test_translation_errors_are_sanitized_and_health_recovers(self):
        turn=self.recognize();path=f"/api/speech/{turn['turn_id']}/translate"
        body={'text':turn['transcript'],'confirmed':True,'revision':0}
        self.mt.translate.side_effect=RuntimeError('SECRET TEST FAILURE')
        response=self.client.post(path,json=body)
        self.assertEqual(response.status_code,502);self.assertNotIn('SECRET',response.get_data(as_text=True))
        self.assertEqual(self.client.get('/health').json['providers']['mt'],'error')
        self.mt.translate.side_effect=None
        self.assertEqual(self.client.post(path,json=body).status_code,200)
        self.assertTrue(self.client.get('/health').json['speech_text_ready'])

    def test_bidirectional_hindi_speech_and_language_errors(self):
        bad=self.client.post('/api/speech/transcribe',data=tone(),headers={**HEADERS,'X-Audio-Language':'en'})
        self.assertEqual(bad.status_code,400);self.assertEqual(bad.json['error']['code'],'invalid_language')
        self.asr.recognize.assert_not_called()
        turn=self.client.post('/api/speech/transcribe',data=tone(),headers={**HEADERS,'X-Audio-Language':'hi'})
        self.assertEqual(turn.status_code,200,turn.json)
        self.assertEqual((turn.json['source'],turn.json['target']),('hi','kn'))
        self.assertEqual(self.asr.recognize.call_args.kwargs['language'],'hi')
        translated=self.client.post(f"/api/speech/{turn.json['turn_id']}/translate",json={'text':'हिन्दी','confirmed':True,'revision':0})
        self.assertEqual(translated.status_code,200,translated.json)
        self.asr.recognize.side_effect=WorkerLanguageError('Not configured')
        unavail=self.client.post('/api/speech/transcribe',data=tone(),headers={**HEADERS,'X-Audio-Language':'hi'})
        self.assertEqual(unavail.status_code,400);self.assertEqual(unavail.json['error']['code'],'language_unavailable')

    def test_tts_confirmation_gate_playback_and_health(self):
        tts=Mock(spec=['synthesize']);tts.loaded=False
        tts.synthesize.return_value=SynthesizedAudio(b'RIFFEXPLICITWAV','audio/wav')
        app=create_app({'TESTING':True,'MODEL_DIR':None,'TRANSLATOR':self.mt,'ASR_PROVIDER':self.asr,'TTS_PROVIDER':tts,'SECRET_KEY':'k'})
        client=app.test_client()
        self.assertIn('Play reviewed translation',client.get('/').get_data(as_text=True))
        turn=client.post('/api/speech/transcribe',data=tone(),headers=HEADERS).json
        base=f"/api/speech/{turn['turn_id']}"
        self.assertEqual(client.post(base+'/synthesize',json={'revision':0}).status_code,409)
        client.post(base+'/translate',json={'text':'ಕನ್ನಡ','confirmed':True,'revision':0})
        self.assertEqual(client.post(base+'/synthesize',json={'revision':1}).status_code,409)
        tts.synthesize.assert_not_called()
        client.post(base+'/review',json={'text':'हिन्दी समीक्षा','confirmed':True,'revision':1})
        self.assertEqual(client.post(base+'/synthesize',data='not json',content_type='text/plain').status_code,415)
        audio_resp=client.post(base+'/synthesize',json={'revision':2})
        self.assertEqual(audio_resp.status_code,200)
        self.assertEqual(audio_resp.mimetype,'audio/wav')
        self.assertEqual(audio_resp.data,b'RIFFEXPLICITWAV')
        self.assertEqual(audio_resp.headers['Cache-Control'],'no-store')
        tts.synthesize.assert_called_once_with('हिन्दी समीक्षा',Language.HINDI)
        tts.loaded=True
        health=client.get('/health').json
        self.assertEqual(health['providers']['tts'],'ready')
        self.assertTrue(health['inference_ready'])
        tts.synthesize.side_effect=RuntimeError('SECRET TTS FAILURE')
        err=client.post(base+'/synthesize',json={'revision':2})
        self.assertEqual(err.status_code,502);self.assertNotIn('SECRET',err.get_data(as_text=True))
        self.assertEqual(client.get('/health').json['providers']['tts'],'error')
