"""Short-lived speech turns. No audio retention, implicit confirmation or clinical judgment."""
from collections import OrderedDict
from copy import deepcopy
import inspect
from threading import RLock
from time import monotonic, perf_counter
from uuid import uuid4

from bhasha_bridge.contracts import Direction, Language, ProviderUnavailableError, SynthesizedAudio


class TurnError(ValueError):
    pass


class SpeechTurns:
    def __init__(self,recognizer,pipeline,*,synthesizer=None,inference_lock=None,ttl=600,capacity=16,clock=monotonic):
        self.recognizer,self.pipeline,self.synthesizer=recognizer,pipeline,synthesizer
        self.inference_lock=inference_lock or RLock()
        self._lock=RLock();self._turns=OrderedDict()
        self.ttl,self.capacity,self.clock=ttl,capacity,clock

    def _purge(self):
        now=self.clock()
        for key in list(self._turns):
            if now-self._turns[key]['created']>=self.ttl:del self._turns[key]

    def _get(self,key,owner):
        self._purge()
        row=self._turns.get(key)
        if row is None or row['owner']!=owner:raise TurnError('Turn missing or expired; transcribe again')
        return row

    def recognize(self,audio,owner,*,source='kn'):
        try:source_lang=Language(source)
        except ValueError as exc:raise TurnError('Select Hindi (hi) or Kannada (kn) speech input') from exc
        target_lang=Language.HINDI if source_lang==Language.KANNADA else Language.KANNADA
        sig=inspect.signature(self.recognizer.recognize)
        accepts_lang=('language' in sig.parameters or any(p.kind==inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()))
        start=perf_counter()
        with self.inference_lock:
            result=self.recognizer.recognize(audio,language=source_lang.value) if accepts_lang else self.recognizer.recognize(audio)
        text=result.get('transcript')
        if not isinstance(text,str) or not text.strip() or len(text)>2000:
            raise TurnError('ASR did not return a usable short transcript')
        public=dict(turn_id=uuid4().hex,revision=0,state='awaiting_transcript_confirmation',
                    source=source_lang.value,target=target_lang.value,asr_transcript=text,transcript=text,
                    timing={**result.get('timing',{}),'recognition_wall_seconds':perf_counter()-start},
                    translation=None,reviewed_translation=None,review_status='unreviewed')
        with self._lock:
            self._purge()
            while len(self._turns)>=self.capacity:self._turns.popitem(last=False)
            self._turns[public['turn_id']]={'owner':owner,'created':self.clock(),'public':public}
        return deepcopy(public)

    def translate(self,key,owner,*,text,mode,confirmed,revision):
        if confirmed is not True:raise TurnError('Explicit transcript confirmation is required')
        if not isinstance(text,str) or not text.strip() or len(text)>2000:raise TurnError('Provide 1–2000 nonempty transcript characters')
        if mode not in ('baseline','glossary'):raise TurnError('Select baseline or glossary')
        with self._lock:
            row=self._get(key,owner);turn=row['public']
            if type(revision) is not int or revision!=turn['revision']:raise TurnError('Stale turn revision')
            turn.update(state='awaiting_transcript_confirmation',transcript=text,
                        translation=None,reviewed_translation=None,review_status='unreviewed')
            direction=Direction(Language(turn['source']),Language(turn['target']))
        start=perf_counter()
        with self.inference_lock:
            result=self.pipeline.run(text,direction,mode)
        with self._lock:
            turn=self._get(key,owner)['public']
            if turn['revision']!=revision:raise TurnError('Stale turn revision')
            turn.update(revision=turn['revision']+1,state='awaiting_translation_review',translation=result,
                        timing={**turn['timing'],'translation_wall_seconds':perf_counter()-start},
                        confirmation_scope='User action required in the UI; not native or clinical validation')
            return deepcopy(turn)

    def invalidate(self,key,owner,revision,*,translation_only=False):
        with self._lock:
            turn=self._get(key,owner)['public']
            if type(revision) is not int or revision!=turn['revision']:raise TurnError('Stale turn revision')
            if translation_only and turn['translation'] is None:raise TurnError('No translation to review')
            turn.update(revision=turn['revision']+1,
                        state='awaiting_translation_review' if translation_only else 'awaiting_transcript_confirmation',
                        translation=turn['translation'] if translation_only else None,
                        reviewed_translation=None,review_status='unreviewed')
            return deepcopy(turn)

    def review(self,key,owner,*,text,confirmed,revision):
        if confirmed is not True:raise TurnError('Explicit translation review is required')
        if not isinstance(text,str) or not text.strip() or len(text)>4000:raise TurnError('Provide a nonempty reviewed translation')
        with self._lock:
            turn=self._get(key,owner)['public']
            if type(revision) is not int or revision!=turn['revision'] or turn['state']!='awaiting_translation_review':
                raise TurnError('Translation is missing, stale or already reviewed')
            # Keep raw model output and warnings; reviewed text is a separate human edit.
            turn.update(revision=turn['revision']+1,state='reviewed_for_communication',
                        reviewed_translation=text,review_status='user_reviewed_not_clinically_validated')
            return deepcopy(turn)

    def discard(self,key,owner):
        with self._lock:
            self._get(key,owner)
            del self._turns[key]

    def synthesize(self,key,owner,*,revision):
        if self.synthesizer is None:
            raise ProviderUnavailableError('Speech synthesis is not configured.')
        with self._lock:
            turn=self._get(key,owner)['public']
            if type(revision) is not int or revision!=turn['revision']:
                raise TurnError('Stale turn revision')
            if turn['state']!='reviewed_for_communication' or not isinstance(turn.get('reviewed_translation'),str) or not turn['reviewed_translation'].strip():
                raise TurnError('Review and confirm the translated text before spoken playback')
            text=turn['reviewed_translation']
            target_lang=Language(turn['target'])
        start=perf_counter()
        with self.inference_lock:
            measured=getattr(self.synthesizer,'synthesize_measured',None)
            if callable(measured):
                result=measured(text,target_lang)
                audio,load,inference,duration=result.audio,result.load_seconds,result.inference_seconds,result.audio_seconds
            else:
                t=perf_counter()
                audio=self.synthesizer.synthesize(text,target_lang)
                load,inference,duration=0.0,perf_counter()-t,0.0
        if not isinstance(audio,SynthesizedAudio) or not audio.content:
            raise RuntimeError('TTS returned empty audio')
        with self._lock:
            turn=self._get(key,owner)['public']
            if turn['revision']!=revision or turn['state']!='reviewed_for_communication':
                raise TurnError('Turn was modified or invalidated before synthesis finished')
            timing={'tts_load_seconds':load,'tts_inference_seconds':inference,'tts_audio_seconds':duration,
                    'tts_wall_seconds':perf_counter()-start}
            turn['timing'].update(timing)
            return {'audio':audio,'timing':timing}
