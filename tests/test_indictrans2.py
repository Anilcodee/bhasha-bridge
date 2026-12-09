"""Explicit model doubles only. No AI libraries, downloads, or clinical references."""

from contextlib import nullcontext
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from bhasha_bridge.contracts import (
    Direction, Language, ModelLoadingError, ProviderUnavailableError,
    TranslationInferenceError, TranslationInputError, Translator,
)
from bhasha_bridge.providers.indictrans2 import (
    IndicTrans2Config, IndicTrans2Translator, _load_runtime, _Runtime,
)

HI_KN = Direction(Language.HINDI, Language.KANNADA)
KN_HI = Direction(Language.KANNADA, Language.HINDI)


class DoubleBatch(dict):
    def __init__(self, token_count=12):
        super().__init__(input_ids=SimpleNamespace(shape=(1, token_count)), attention_mask="TEST MASK")
        self.device = None

    def to(self, device):
        self.device = device
        return self


def runtime_double():
    """Outputs are test markers, never offered as actual model translations."""
    torch = SimpleNamespace(inference_mode=Mock(side_effect=nullcontext), cuda=Mock())
    tokenizer = Mock(return_value=DoubleBatch())
    tokenizer.batch_decode.return_value = ["DECODED TEST DOUBLE"]
    model = Mock()
    model.generate.return_value = "GENERATED TEST DOUBLE"
    processor = Mock()
    processor.preprocess_batch.return_value = ["PREPROCESSED TEST DOUBLE"]
    processor.postprocess_batch.return_value = ["TEST DOUBLE OUTPUT"]
    return _Runtime(torch, tokenizer, model, Mock(return_value=processor))


class IndicTrans2Tests(unittest.TestCase):
    def setUp(self):
        self.runtime = runtime_double()
        self.processor = self.runtime.processor_factory.return_value
        self.loader = Mock(return_value=self.runtime)
        self.provider: Translator = IndicTrans2Translator(_loader=self.loader)

    def test_both_directions_map_model_codes_and_preserve_unicode(self):
        cases = (
            (HI_KN, "  मुझे दो दिन से बुखार है। BP high  ", "hin_Deva", "kan_Knda", "TEST DOUBLE ಕನ್ನಡ"),
            (KN_HI, "ಇದು ಪರೀಕ್ಷೆ. BP high", "kan_Knda", "hin_Deva", "TEST DOUBLE हिन्दी"),
        )
        for direction, text, src, tgt, output in cases:
            with self.subTest(direction=direction):
                self.processor.postprocess_batch.return_value = [output]
                self.assertEqual(self.provider.translate(text, direction), output)
                self.processor.preprocess_batch.assert_called_with([text], src_lang=src, tgt_lang=tgt)
                self.processor.postprocess_batch.assert_called_with(["DECODED TEST DOUBLE"], lang=tgt)
        self.loader.assert_called_once()

    def test_lazy_loading_reuse_and_separate_timings(self):
        self.loader.assert_not_called()
        self.assertFalse(self.provider.loaded)
        with patch("bhasha_bridge.providers.indictrans2.perf_counter", side_effect=[1., 3., 5., 12., 20., 24.]):
            first = self.provider.translate_measured("test", HI_KN)
            second = self.provider.translate_measured("test", KN_HI)
        self.assertEqual((first.load_seconds, first.inference_seconds), (2., 7.))
        self.assertEqual((second.load_seconds, second.inference_seconds), (0., 4.))
        self.assertTrue(self.provider.loaded)
        self.loader.assert_called_once()

    def test_empty_whitespace_and_nonstring_rejected_before_load(self):
        for text in ("", " \t\r\n", "\u2003", None, b"test"):
            with self.subTest(text=text), self.assertRaises(TranslationInputError):
                self.provider.translate(text, HI_KN)
        self.loader.assert_not_called()

    def test_invalid_directions_rejected_before_load(self):
        for direction in (None, ("hi", "kn"), "en-kn"):
            with self.subTest(direction=direction), self.assertRaises(TranslationInputError):
                self.provider.translate("test", direction)
        for source, target in (("hi", "kn"), (Language.HINDI, Language.HINDI), ("en", Language.KANNADA)):
            with self.subTest(source=source), self.assertRaises(ValueError):
                Direction(source, target)
        self.loader.assert_not_called()

    def test_model_failure_is_unavailable_and_can_be_retried(self):
        self.loader.side_effect = [RuntimeError("TEST LOAD FAILURE"), self.runtime]
        with self.assertRaises(ModelLoadingError) as caught:
            self.provider.translate("test", HI_KN)
        self.assertIsInstance(caught.exception, ProviderUnavailableError)
        self.assertFalse(self.provider.loaded)
        self.assertEqual(self.provider.translate("test", HI_KN), "TEST DOUBLE OUTPUT")
        self.assertEqual(self.loader.call_count, 2)

    def test_input_is_not_silently_truncated_and_generation_is_deterministic(self):
        self.provider.translate("test", HI_KN)
        self.assertFalse(self.runtime.tokenizer.call_args.kwargs["truncation"])
        opts = self.runtime.model.generate.call_args.kwargs
        self.assertFalse(opts["do_sample"])
        self.assertEqual(opts["num_beams"], 5)
        self.assertEqual(opts["max_new_tokens"], 256)
        self.assertEqual(opts["num_return_sequences"], 1)
        self.runtime.torch.inference_mode.assert_called_once()

    def test_too_many_input_tokens_rejected_before_generation(self):
        self.runtime.tokenizer.return_value = DoubleBatch(token_count=257)
        with self.assertRaises(TranslationInputError):
            self.provider.translate("test", HI_KN)
        self.runtime.model.generate.assert_not_called()

    def test_stage_errors_are_not_passed_through_or_echoed(self):
        for stage in (self.processor.preprocess_batch, self.runtime.tokenizer,
                      self.runtime.model.generate, self.runtime.tokenizer.batch_decode,
                      self.processor.postprocess_batch):
            with self.subTest(stage=stage):
                stage.side_effect = RuntimeError("PRIVATE TEST INPUT")
                with self.assertRaises(TranslationInferenceError) as caught:
                    self.provider.translate("PRIVATE TEST INPUT", HI_KN)
                self.assertNotIn("PRIVATE TEST INPUT", str(caught.exception))
                stage.side_effect = None

    def test_empty_or_malformed_results_fail(self):
        for output in ([], [""], ["   "], [None], ["one", "two"]):
            with self.subTest(output=output), self.assertRaises(TranslationInferenceError):
                self.processor.postprocess_batch.return_value = output
                self.provider.translate("test", HI_KN)

    def test_failed_turn_cannot_reuse_stale_processor_state(self):
        first = Mock()
        first.preprocess_batch.side_effect = RuntimeError("TEST FAILURE WITH STALE MAPPING")
        self.runtime.processor_factory.side_effect = [first, self.processor]
        with self.assertRaises(TranslationInferenceError):
            self.provider.translate("test", HI_KN)
        self.assertEqual(self.provider.translate("test", KN_HI), "TEST DOUBLE OUTPUT")
        self.assertEqual(self.runtime.processor_factory.call_count, 2)
        self.loader.assert_called_once()

    def test_cuda_timing_synchronizes_and_records_float16(self):
        provider = IndicTrans2Translator(IndicTrans2Config(device="cuda"), _loader=self.loader)
        provider.translate("test", HI_KN)
        self.assertEqual(self.runtime.torch.cuda.synchronize.call_count, 2)
        self.assertEqual(provider.model_info()["dtype"], "float16")

    def test_bad_configuration_rejected(self):
        for kwargs in ({"device": "mps"}, {"num_beams": 0}, {"max_new_tokens": -1}, {"max_input_tokens": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                IndicTrans2Config(**kwargs)


class LocalLoaderTests(unittest.TestCase):
    def test_missing_configuration_or_files_fail_without_imports(self):
        with TemporaryDirectory() as directory, patch("bhasha_bridge.providers.indictrans2.import_module") as imports:
            for config in (IndicTrans2Config(), IndicTrans2Config(model_dir=Path(directory))):
                with self.subTest(config=config), self.assertRaises(ModelLoadingError):
                    _load_runtime(config)
            Path(directory, "config.json").write_text("{}")
            with self.assertRaisesRegex(ModelLoadingError, "safetensors"):
                _load_runtime(IndicTrans2Config(model_dir=Path(directory)))
            imports.assert_not_called()

    def test_custom_code_requires_explicit_opt_in(self):
        with TemporaryDirectory() as directory, patch("bhasha_bridge.providers.indictrans2.import_module") as imports:
            Path(directory, "config.json").write_text("{}")
            Path(directory, "model.safetensors").touch()
            with self.assertRaisesRegex(ModelLoadingError, "trust-model-code"):
                _load_runtime(IndicTrans2Config(model_dir=Path(directory)))
            imports.assert_not_called()

    def test_optional_dependencies_missing_or_broken(self):
        with TemporaryDirectory() as directory:
            Path(directory, "config.json").write_text("{}")
            Path(directory, "model.safetensors").touch()
            config = IndicTrans2Config(model_dir=Path(directory), trust_model_code=True)
            for error in (ImportError("missing"), OSError("broken DLL")):
                with patch("bhasha_bridge.providers.indictrans2.import_module", side_effect=error):
                    with self.assertRaisesRegex(ModelLoadingError, "dependencies"):
                        _load_runtime(config)

    def test_real_loader_options_are_local_only_cpu_eager_and_eval(self):
        with TemporaryDirectory() as directory:
            Path(directory, "config.json").write_text("{}")
            Path(directory, "model.safetensors").touch()
            torch = SimpleNamespace(float32="F32 TEST", float16="F16 TEST", cuda=Mock())
            transformers = SimpleNamespace(AutoTokenizer=Mock(), AutoModelForSeq2SeqLM=Mock())
            processor = SimpleNamespace(IndicProcessor=Mock())
            with patch("bhasha_bridge.providers.indictrans2.import_module", side_effect=[torch, transformers, processor]):
                runtime = _load_runtime(IndicTrans2Config(model_dir=Path(directory), trust_model_code=True))
            for factory in (transformers.AutoTokenizer, transformers.AutoModelForSeq2SeqLM):
                kwargs = factory.from_pretrained.call_args.kwargs
                self.assertTrue(kwargs["local_files_only"])
                self.assertTrue(kwargs["trust_remote_code"])
                self.assertEqual(factory.from_pretrained.call_args.args[0], str(Path(directory).resolve()))
            kwargs = transformers.AutoModelForSeq2SeqLM.from_pretrained.call_args.kwargs
            self.assertTrue(kwargs["use_safetensors"])
            self.assertEqual(kwargs["torch_dtype"], "F32 TEST")
            self.assertEqual(kwargs["attn_implementation"], "eager")
            model = transformers.AutoModelForSeq2SeqLM.from_pretrained.return_value
            model.to.assert_called_once_with("cpu")
            model.to.return_value.eval.assert_called_once()
            processor.IndicProcessor.assert_not_called()
            runtime.processor_factory()
            processor.IndicProcessor.assert_called_once_with(inference=True)

    def test_flask_startup_and_adapter_import_never_import_ai_or_use_network(self):
        script = '''
import importlib.abc, sys
from unittest.mock import patch
class NoAI(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'torch', 'transformers', 'IndicTransToolkit', 'huggingface_hub'}:
            raise AssertionError('Unexpected AI import: ' + fullname)
sys.meta_path.insert(0, NoAI())
with patch('socket.socket.connect', side_effect=AssertionError('Unexpected network access')):
    from bhasha_bridge import create_app
    from bhasha_bridge.providers.indictrans2 import IndicTrans2Translator
    import bhasha_bridge.translate
    assert not IndicTrans2Translator().loaded
    client = create_app({'TESTING': True}).test_client()
    assert client.get('/').status_code == 200
    assert client.get('/health').json['providers']['mt'] == 'unconfigured'
    assert client.get('/health').json['inference_ready'] is False
'''
        completed = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(completed.returncode, 0, completed.stderr)


if __name__ == "__main__":
    unittest.main()
