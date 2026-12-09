"""Opt-in live local Flask + real persistent ASR/MT. No downloads or expert judgments."""
import http.cookiejar
import json
import os
from pathlib import Path
import unittest
import urllib.error
import urllib.parse
import urllib.request


@unittest.skipUnless(os.environ.get('BHASHA_RUN_SPEECH_INTEGRATION')=='1','Real speech-to-text pipeline is explicitly opt-in')
class RealSpeechPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=os.environ.get('BHASHA_SPEECH_URL','http://127.0.0.1:5055').rstrip('/')
        parsed=urllib.parse.urlsplit(cls.base)
        if parsed.scheme!='http' or parsed.hostname not in ('127.0.0.1','localhost','::1'):
            raise ValueError('Integration tests are local-only')
        cls.wav=Path(os.environ['BHASHA_ASR_WAV'])

    def setUp(self):
        self.http=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(self,path,body=None,*,raw=False,method=None):
        headers={}
        if raw:
            headers={'Content-Type':'audio/wav','X-Audio-Permission':'confirmed','X-Audio-Kind':'licensed-public'}
        elif body is not None:headers={'Content-Type':'application/json'};body=json.dumps(body,ensure_ascii=False).encode('utf-8')
        req=urllib.request.Request(self.base+path,data=body,headers=headers,method=method)
        try:
            with self.http.open(req,timeout=150) as response:return response.status,json.load(response)
        except urllib.error.HTTPError as error:return error.code,json.load(error)

    def test_actual_confirmation_modes_reuse_review_and_invalidation(self):
        _,before=self.request('/health')
        for mode in ('baseline','glossary'):
            status,turn=self.request('/api/speech/transcribe',self.wav.read_bytes(),raw=True)
            self.assertEqual(status,200,turn)
            self.assertRegex(turn['asr_transcript'],r'[\u0c80-\u0cff]')
            self.assertIsNone(turn['translation'])
            base=f"/api/speech/{turn['turn_id']}"
            body={'text':turn['transcript'],'revision':0,'mode':mode}
            self.assertEqual(self.request(base+'/translate',body)[0],400)
            status,translated=self.request(base+'/translate',{**body,'confirmed':True})
            self.assertEqual(status,200,translated)
            self.assertRegex(translated['translation']['translation'],r'[\u0900-\u097f]')
            self.assertIn('warnings',translated['translation'])
            self.assertEqual(translated['translation']['mode'],mode)
            status,reviewed=self.request(base+'/review',{'text':translated['translation']['translation'],'confirmed':True,'revision':1})
            self.assertEqual(status,200,reviewed)
            self.assertEqual(reviewed['state'],'reviewed_for_communication')
            status,invalid=self.request(base+'/invalidate',{'scope':'transcript','revision':2})
            self.assertEqual(status,200);self.assertIsNone(invalid['translation'])
            self.assertEqual(self.request(base+'/review',{'text':'stale','confirmed':True,'revision':2})[0],409)
            self.assertEqual(self.request(base,method='DELETE')[0],200)
            print(json.dumps({'scope':'programmatic test actions, not native/clinical review','actual_turn':translated},ensure_ascii=False))
            if mode=='glossary':self.assertEqual(turn['timing']['load_seconds'],0)
        _,after=self.request('/health')
        self.assertEqual(before['asr']['instance'],after['asr']['instance'])
        self.assertEqual(after['providers']['asr'],'ready')
        self.assertEqual(after['providers']['mt'],'ready')

    def test_bidirectional_cascade_with_tts_when_configured(self):
        hi_wav=os.environ.get('BHASHA_HI_ASR_WAV')
        if not hi_wav:
            self.skipTest('BHASHA_HI_ASR_WAV not set for bidirectional live test')
        _,health=self.request('/health')
        if not health.get('tts',{}).get('configured'):
            self.skipTest('TTS not configured on running server')
        for src_lang,wav_path in (('kn',self.wav),('hi',Path(hi_wav))):
            req=urllib.request.Request(
                self.base+'/api/speech/transcribe',
                data=wav_path.read_bytes(),
                headers={'Content-Type':'audio/wav','X-Audio-Permission':'confirmed',
                         'X-Audio-Kind':'licensed-public','X-Audio-Language':src_lang},
            )
            with self.http.open(req,timeout=150) as resp:
                self.assertEqual(resp.status,200)
                turn=json.load(resp)
            base=f"/api/speech/{turn['turn_id']}"
            status,translated=self.request(base+'/translate',{'text':turn['transcript'],'revision':0,'confirmed':True,'mode':'glossary'})
            self.assertEqual(status,200,translated)
            status,reviewed=self.request(base+'/review',{'text':translated['translation']['translation'],'confirmed':True,'revision':1})
            self.assertEqual(status,200,reviewed)
            # Confirm unreviewed revision is rejected and reviewed revision returns WAV audio.
            self.assertEqual(self.request(base+'/synthesize',{'revision':1})[0],409)
            synth_req=urllib.request.Request(
                self.base+base+'/synthesize',
                data=json.dumps({'revision':2}).encode('utf-8'),
                headers={'Content-Type':'application/json'},
            )
            with self.http.open(synth_req,timeout=150) as audio_resp:
                self.assertEqual(audio_resp.status,200)
                wav_bytes=audio_resp.read()
                self.assertTrue(wav_bytes.startswith(b'RIFF'))
                self.assertGreater(len(wav_bytes),44)
            self.assertEqual(self.request(base,method='DELETE')[0],200)
        _,after=self.request('/health')
        self.assertTrue(after['inference_ready'])
        self.assertEqual(after['providers']['tts'],'ready')

    def test_existing_text_directions_still_work(self):
        for source,target,text,script in [('kn','hi','ನನಗೆ ಜ್ವರ ಇಲ್ಲ.',r'[\u0900-\u097f]'),('hi','kn','मुझे बुखार नहीं है।',r'[\u0c80-\u0cff]')]:
            status,result=self.request('/api/translate',{'source':source,'target':target,'text':text,'mode':'baseline'})
            self.assertEqual(status,200,result);self.assertRegex(result['translation'],script)
