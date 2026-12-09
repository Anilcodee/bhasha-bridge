"""Flask text baseline. Startup never imports AI libraries or loads/downloads weights."""

import os
from threading import RLock
from pathlib import Path
from time import perf_counter

from bhasha_bridge.pipeline import TranslationPipeline
from bhasha_bridge.glossary import GlossaryError

from flask import Flask, jsonify, render_template, request

from bhasha_bridge.contracts import (
    Direction, Language, ProviderUnavailableError, TranslationInferenceError,
    TranslationInputError, UnconfiguredTranslator,
)


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        MODEL_DIR=os.environ.get("BHASHA_MODEL_DIR"),
        TRUST_MODEL_CODE=os.environ.get("BHASHA_TRUST_MODEL_CODE") == "1",
        MODEL_DEVICE=os.environ.get("BHASHA_MODEL_DEVICE", "cpu"),
        MAX_CONTENT_LENGTH=16 * 1024,
        ASR_SOCKET=os.environ.get('BHASHA_ASR_SOCKET'),
        SECRET_KEY=os.urandom(32),SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Strict',
        TRUSTED_HOSTS=['localhost','127.0.0.1','[::1]'],
    )
    if test_config is not None:
        app.config.update(test_config)
    app.json.ensure_ascii = False

    translator = app.config.get("TRANSLATOR")
    configured = translator is not None or bool(app.config["MODEL_DIR"])
    if translator is None and configured:
        # This module is lightweight; the provider's first valid request imports AI libraries.
        from bhasha_bridge.providers.indictrans2 import IndicTrans2Config, IndicTrans2Translator
        translator = IndicTrans2Translator(IndicTrans2Config(
            model_dir=Path(app.config["MODEL_DIR"]),
            device=app.config["MODEL_DEVICE"],
            trust_model_code=app.config["TRUST_MODEL_CODE"],
        ))
    if translator is None:
        translator = UnconfiguredTranslator()
    app.extensions["translator"] = translator
    pipeline = TranslationPipeline(translator, app.config.get("GLOSSARY_PATH"))
    app.extensions["translation_pipeline"] = pipeline
    translation_state = {"status": "configured" if configured else "unconfigured", "last_error": None}
    inference_lock=RLock()
    from bhasha_bridge.speech_api import register_speech
    speech_configured=register_speech(app,pipeline,inference_lock,translation_state)

    @app.get("/")
    def index():
        return render_template("index.html", translation_configured=configured,speech_configured=speech_configured and configured)

    @app.get("/health")
    def health():
        asr_status='unconfigured';asr_info={'configured':speech_configured,'loaded':False}
        if speech_configured:
            if not inference_lock.acquire(blocking=False):asr_status='busy';asr_info['busy']=True
            else:
                try:
                    asr_info.update(app.extensions['asr_client'].health())
                    asr_status='ready' if asr_info.get('loaded') else 'configured'
                except ProviderUnavailableError:asr_status='unavailable_or_busy'
                finally:inference_lock.release()
        return {
            "service": "bhasha-bridge",
            "status": "ok",
            "stage": "kannada_speech_text" if speech_configured and configured else ("text_baseline" if configured else "scaffold"),
            # Full speech interpretation is still unavailable, even when text MT works.
            "inference_ready": False,
            "translation_ready": translation_state["status"] == "ready",
            "providers": {"asr": asr_status, "mt": translation_state["status"], "tts": "unconfigured"},
            "speech_text_ready":asr_status=='ready' and translation_state['status']=='ready',
            "asr":asr_info,
            "translation": {
                "configured": configured,
                "loaded": bool(getattr(translator, "loaded", False)),
                "last_error": translation_state["last_error"],
            },
        }

    def error_response(code, message, status):
        return jsonify(error={"code": code, "message": message}), status

    @app.errorhandler(413)
    def too_large(_error):
        if request.blueprint=='speech':return error_response('request_too_large','The audio request exceeds 20 MiB or the JSON request exceeds 16 KiB.',413)
        return error_response("request_too_large", "The text request exceeds 16 KiB.", 413)

    @app.post("/api/translate")
    def translate_text():
        if not request.is_json:
            return error_response("json_required", "Send a JSON text request.", 415)
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return error_response("invalid_request", "A JSON object with source, target and text is required.", 400)
        try:
            source, target, text = data.get("source"), data.get("target"), data.get("text")
            direction = Direction(Language(source), Language(target))
            mode = data.get("mode", "baseline")
            if mode not in ("baseline", "glossary"):
                raise ValueError("Invalid mode")
            if not isinstance(text, str) or not text.strip() or len(text) > 2000:
                raise TranslationInputError("Provide 1-2000 characters of nonempty text.")
        except (ValueError, TypeError):
            return error_response("invalid_input", "Use hi->kn or kn->hi and 1-2000 characters of nonempty text.", 400)
        try:
            with inference_lock:result = pipeline.run(text, direction, mode)
        except TranslationInputError:
            return error_response("input_limit", "Input exceeds the model token limit; use shorter text.", 400)
        except GlossaryError:
            return error_response("glossary_failed", "Terminology processing failed. No assisted translation returned; select baseline explicitly if needed.", 422)
        except ProviderUnavailableError:
            translation_state.update(status="error" if configured else "unconfigured", last_error="provider_unavailable")
            return error_response("provider_unavailable", "Translation is unavailable. Check the local model configuration and runtime.", 503)
        except Exception:
            # No exception text, utterance, or traceback enters the response or application log.
            translation_state.update(status="error", last_error="inference_failed")
            return error_response("inference_failed", "The model could not translate this text. Try again with a shorter utterance.", 502)
        translation_state.update(status="ready", last_error=None)
        return {"source": source, "target": target, **result}

    return app
