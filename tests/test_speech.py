"""Explicit doubles for confirmation/state boundaries; no model or audio acquisition."""
from unittest import TestCase
from unittest.mock import Mock

from bhasha_bridge.contracts import Language, ProviderUnavailableError, SynthesizedAudio
from bhasha_bridge.speech import SpeechTurns,TurnError


class SpeechTurnTests(TestCase):
    def setUp(self):
        self.asr=Mock();self.asr.recognize.return_value={'transcript':'EXPLICIT TEST DOUBLE ಕನ್ನಡ','timing':{'load_seconds':1}}
        self.pipeline=Mock();self.pipeline.run.return_value={'translation':'EXPLICIT TEST DOUBLE हिन्दी','warnings':[{'code':'test_warning'}]}
        self.now=0
        self.service=SpeechTurns(self.asr,self.pipeline,clock=lambda:self.now,ttl=10,capacity=2)
        self.turn=self.service.recognize(b'EXPLICIT TEST AUDIO DOUBLE','owner')

    def translate(self,**overrides):
        params=dict(text='EXPLICIT CORRECTED ಕನ್ನಡ',mode='glossary',confirmed=True,revision=self.turn['revision'])
        params.update(overrides)
        return self.service.translate(self.turn['turn_id'],'owner',**params)

    def test_asr_never_automatically_translates(self):
        self.pipeline.run.assert_not_called()
        self.assertEqual(self.turn['state'],'awaiting_transcript_confirmation')
        self.assertNotIn('audio',self.service._turns[self.turn['turn_id']])

    def test_confirmation_and_unicode_modes_preserve_original(self):
        for value in (False,None,'true',1):
            with self.subTest(value=value),self.assertRaises(TurnError):self.translate(confirmed=value)
        self.pipeline.run.assert_not_called()
        result=self.translate()
        self.assertEqual(result['transcript'],'EXPLICIT CORRECTED ಕನ್ನಡ')
        self.assertEqual(result['asr_transcript'],self.turn['asr_transcript'])
        self.assertEqual(result['translation']['warnings'],[{'code':'test_warning'}])
        self.assertEqual(self.pipeline.run.call_args.args[2],'glossary')
        self.assertEqual(result['review_status'],'unreviewed')

    def test_owner_revision_expiry_and_capacity(self):
        with self.assertRaises(TurnError):self.service.discard(self.turn['turn_id'],'other')
        with self.assertRaises(TurnError):self.translate(revision=True)
        with self.assertRaises(TurnError):self.translate(revision=99)
        self.now=10
        with self.assertRaises(TurnError):self.translate()
        self.turn=self.service.recognize(b'double','owner')
        for _ in range(2):self.service.recognize(b'double','owner')
        with self.assertRaises(TurnError):self.translate()

    def test_review_and_edits_invalidate_previous_confirmation(self):
        result=self.translate()
        with self.assertRaises(TurnError):self.service.review(result['turn_id'],'owner',text='test',confirmed=False,revision=1)
        reviewed=self.service.review(result['turn_id'],'owner',text='EXPLICIT HUMAN EDIT DOUBLE',confirmed=True,revision=1)
        self.assertEqual(reviewed['reviewed_translation'],'EXPLICIT HUMAN EDIT DOUBLE')
        self.assertEqual(reviewed['translation']['translation'],'EXPLICIT TEST DOUBLE हिन्दी')
        invalid=self.service.invalidate(result['turn_id'],'owner',2,translation_only=True)
        self.assertEqual(invalid['state'],'awaiting_translation_review')
        self.assertIsNone(invalid['reviewed_translation'])
        invalid=self.service.invalidate(result['turn_id'],'owner',3)
        self.assertIsNone(invalid['translation'])
        with self.assertRaises(TurnError):self.service.review(result['turn_id'],'owner',text='stale',confirmed=True,revision=4)

    def test_failure_clears_previous_output_and_allows_retry(self):
        result=self.translate()
        self.turn=result
        self.pipeline.run.side_effect=RuntimeError('EXPLICIT TEST FAILURE')
        with self.assertRaises(RuntimeError):self.translate()
        self.pipeline.run.side_effect=None
        result=self.translate()
        self.assertEqual(result['revision'],2)
        self.service.discard(result['turn_id'],'owner')
        with self.assertRaises(TurnError):self.translate()

    def test_discard_during_translation_does_not_resurrect_turn(self):
        def discard_mid_run(*_args):
            self.service.discard(self.turn['turn_id'],'owner')
            return {'translation':'EXPLICIT TEST DOUBLE हिन्दी','warnings':[]}
        self.pipeline.run.side_effect=discard_mid_run
        with self.assertRaises(TurnError):self.translate()
        with self.assertRaises(TurnError):self.service.invalidate(self.turn['turn_id'],'owner',0)

    def test_invalid_asr_and_text_fail_clearly(self):
        for text in ('',' ',None):
            with self.assertRaises(TurnError):self.translate(text=text)
        with self.assertRaises(TurnError):self.translate(mode='protected')
        self.asr.recognize.return_value={'transcript':''}
        with self.assertRaises(TurnError):self.service.recognize(b'double','owner')
        with self.assertRaises(TurnError):self.service.recognize(b'double','owner',source='en')

    def test_hindi_source_turn_targets_kannada(self):
        from bhasha_bridge.contracts import Direction, Language
        self.asr.recognize.return_value={'transcript':'EXPLICIT TEST DOUBLE हिन्दी','timing':{'load_seconds':0}}
        self.pipeline.run.return_value={'translation':'EXPLICIT TEST DOUBLE ಕನ್ನಡ','warnings':[]}
        hi_turn=self.service.recognize(b'EXPLICIT TEST AUDIO DOUBLE','owner',source='hi')
        self.assertEqual((hi_turn['source'],hi_turn['target']),('hi','kn'))
        self.assertEqual(self.asr.recognize.call_args.kwargs['language'],'hi')
        translated=self.service.translate(hi_turn['turn_id'],'owner',text=hi_turn['transcript'],mode='baseline',confirmed=True,revision=0)
        self.assertEqual(self.pipeline.run.call_args.args[1],Direction(Language.HINDI,Language.KANNADA))
        self.assertEqual(translated['translation']['translation'],'EXPLICIT TEST DOUBLE ಕನ್ನಡ')

    def test_tts_requires_reviewed_turn_and_uses_reviewed_text(self):
        with self.assertRaises(ProviderUnavailableError):
            self.service.synthesize(self.turn['turn_id'],'owner',revision=0)
        tts=Mock(spec=['synthesize']);tts.synthesize.return_value=SynthesizedAudio(b'RIFFTESTWAV','audio/wav')
        svc=SpeechTurns(self.asr,self.pipeline,synthesizer=tts,clock=lambda:self.now)
        t=svc.recognize(b'wav','owner',source='kn')
        with self.assertRaises(TurnError):svc.synthesize(t['turn_id'],'owner',revision=0)
        t=svc.translate(t['turn_id'],'owner',text='ಕನ್ನಡ',mode='baseline',confirmed=True,revision=0)
        with self.assertRaises(TurnError):svc.synthesize(t['turn_id'],'owner',revision=1)
        tts.synthesize.assert_not_called()
        t=svc.review(t['turn_id'],'owner',text='समीक्षित हिन्दी',confirmed=True,revision=1)
        with self.assertRaises(TurnError):svc.synthesize(t['turn_id'],'owner',revision=1)
        out=svc.synthesize(t['turn_id'],'owner',revision=2)
        self.assertEqual(out['audio'].content,b'RIFFTESTWAV')
        tts.synthesize.assert_called_once_with('समीक्षित हिन्दी',Language.HINDI)
        svc.invalidate(t['turn_id'],'owner',2,translation_only=True)
        with self.assertRaises(TurnError):svc.synthesize(t['turn_id'],'owner',revision=3)
