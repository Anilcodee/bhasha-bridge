"""Local Flask speech boundary. No NeMo imports, retained audio or automatic translation."""
from functools import wraps
import secrets
from time import perf_counter

from flask import Blueprint,Response,jsonify,request,session
from werkzeug.exceptions import HTTPException

from bhasha_bridge.asr_client import AsrWorkerClient, WorkerLanguageError
from bhasha_bridge.audio import AudioValidationError,inspect_wav
from bhasha_bridge.contracts import ProviderUnavailableError,TranslationInputError
from bhasha_bridge.glossary import GlossaryError
from bhasha_bridge.speech import SpeechTurns,TurnError


def register_speech(app,pipeline,inference_lock,translation_state,synthesizer=None,tts_state=None):
    provider=app.config.get('ASR_PROVIDER')
    if provider is None and app.config.get('ASR_SOCKET'):provider=AsrWorkerClient(app.config['ASR_SOCKET'])
    if synthesizer is None:synthesizer=app.config.get('TTS_PROVIDER')
    if tts_state is None:tts_state={'status':'configured' if synthesizer is not None else 'unconfigured','last_error':None}
    service=SpeechTurns(provider,pipeline,synthesizer=synthesizer,inference_lock=inference_lock,
                        ttl=app.config.get('SPEECH_TTL',600),capacity=app.config.get('SPEECH_CAPACITY',16)) if provider else None
    app.extensions['speech_turns']=service
    app.extensions['asr_client']=provider
    app.extensions['tts_provider']=synthesizer
    bp=Blueprint('speech',__name__,url_prefix='/api/speech')

    def error(code,message,status):return jsonify(error={'code':code,'message':message}),status

    @app.before_request
    def speech_boundary():
        if request.blueprint!='speech':return
        # Dedicated binary route; retain the existing 16 KiB text/JSON limit elsewhere.
        if request.endpoint=='speech.transcribe':request.max_content_length=20*1024*1024
        if request.method!='GET':
            origin=request.headers.get('Origin')
            if (origin and origin!=request.host_url.rstrip('/')) or request.headers.get('Sec-Fetch-Site')=='cross-site':
                return error('origin_rejected','Use the local Bhasha Bridge page.',403)
        if service is None:return error('asr_unconfigured','Start/configure the separate local Kannada ASR worker.',503)

    def owner():
        if 'speech_owner' not in session:session['speech_owner']=secrets.token_hex(24)
        return session['speech_owner']

    def boundary(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            try:return fn(*args,**kwargs)
            except WorkerLanguageError as exc:return error('language_unavailable',str(exc),400)
            except AudioValidationError:return error('invalid_audio','Use a non-silent integer PCM WAV, 8–96 kHz, mono/stereo, at most 30 seconds and 20 MiB.',400)
            except TurnError as exc:return error('turn_conflict',str(exc),409)
            except TranslationInputError:return error('input_limit','Use a shorter transcript.',400)
            except GlossaryError:return error('glossary_failed','Glossary processing failed; no assisted output returned.',422)
            except HTTPException:raise
            except ProviderUnavailableError:
                if request.endpoint=='speech.translate':translation_state.update(status='error',last_error='provider_unavailable')
                elif request.endpoint=='speech.synthesize':tts_state.update(status='error' if synthesizer is not None else 'unconfigured',last_error='provider_unavailable')
                return error('provider_unavailable','A local model worker/runtime is unavailable or timed out. Check the launcher and retry.',503)
            except Exception:
                if request.endpoint=='speech.translate':translation_state.update(status='error',last_error='inference_failed')
                elif request.endpoint=='speech.synthesize':tts_state.update(status='error',last_error='inference_failed')
                return error('inference_failed','This turn could not be processed. No replacement output was generated.',502)
        return wrapped

    def data():
        if not request.is_json:return None
        body=request.get_json(silent=True)
        return body if isinstance(body,dict) else None

    @bp.post('/transcribe')
    @boundary
    def transcribe():
        if request.mimetype not in ('audio/wav','audio/x-wav'):return error('wav_required','Send PCM WAV audio.',415)
        if request.headers.get('X-Audio-Permission')!='confirmed' or request.headers.get('X-Audio-Kind') not in ('licensed-public','fictional-consented'):
            return error('permission_required','Confirm appropriate recording permission and fictional or licensed-public audio.',400)
        source_lang=request.headers.get('X-Audio-Language','kn')
        if source_lang not in ('hi','kn'):return error('invalid_language','Select Hindi (hi) or Kannada (kn) audio language.',400)
        audio=request.get_data(cache=False)
        start=perf_counter();inspect_wav(audio);validation=perf_counter()-start
        turn=service.recognize(audio,owner(),source=source_lang)
        turn['timing']['http_audio_validation_seconds']=validation
        return turn

    @bp.post('/<turn_id>/translate')
    @boundary
    def translate(turn_id):
        body=data()
        if body is None:return error('json_required','Send a JSON object.',415)
        if body.get('confirmed') is not True:return error('confirmation_required','Review and explicitly confirm the recognized transcript before translation.',400)
        result=service.translate(turn_id,owner(),text=body.get('text'),mode=body.get('mode','baseline'),
                                 confirmed=body['confirmed'],revision=body.get('revision'))
        translation_state.update(status='ready',last_error=None)
        return result

    @bp.post('/<turn_id>/review')
    @boundary
    def review(turn_id):
        body=data()
        if body is None:return error('json_required','Send a JSON object.',415)
        return service.review(turn_id,owner(),text=body.get('text'),confirmed=body.get('confirmed'),revision=body.get('revision'))

    @bp.post('/<turn_id>/invalidate')
    @boundary
    def invalidate(turn_id):
        body=data()
        if body is None:return error('json_required','Send a JSON object.',415)
        if body.get('scope') not in ('transcript','translation'):return error('invalid_scope','Select transcript or translation.',400)
        return service.invalidate(turn_id,owner(),body.get('revision'),translation_only=body['scope']=='translation')

    @bp.post('/<turn_id>/synthesize')
    @boundary
    def synthesize(turn_id):
        body=data()
        if body is None:return error('json_required','Send a JSON object.',415)
        result=service.synthesize(turn_id,owner(),revision=body.get('revision'))
        tts_state.update(status='ready',last_error=None)
        audio=result['audio'];timing=result['timing']
        resp=Response(audio.content,mimetype=audio.media_type)
        resp.headers['X-TTS-Load-Seconds']=f"{timing['tts_load_seconds']:.4f}"
        resp.headers['X-TTS-Inference-Seconds']=f"{timing['tts_inference_seconds']:.4f}"
        resp.headers['X-TTS-Audio-Seconds']=f"{timing['tts_audio_seconds']:.4f}"
        return resp

    @bp.delete('/<turn_id>')
    @boundary
    def discard(turn_id):
        service.discard(turn_id,owner())
        return {'discarded':True}

    app.register_blueprint(bp)
    @app.after_request
    def no_speech_cache(response):
        if request.blueprint=='speech':response.headers['Cache-Control']='no-store'
        return response
    return service is not None
