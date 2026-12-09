"""CLI contract checks with a clearly identified test double."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from bhasha_bridge.contracts import ModelLoadingError, TranslationInferenceError, TranslationInputError
from bhasha_bridge.providers.indictrans2 import TranslationResult
from bhasha_bridge.translate import main


class CliTests(unittest.TestCase):
    def run_cli(self, args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = main(args)
        return status, stdout.getvalue(), stderr.getvalue()

    @patch("bhasha_bridge.translate.IndicTrans2Translator")
    def test_both_directions_keep_translation_and_metadata_separate(self, factory):
        factory.return_value.translate_measured.return_value = TranslationResult("TEST DOUBLE ಕನ್ನಡ हिन्दी", 1.5, 0.25)
        factory.return_value.model_info.return_value = {"model_id": "EXPLICIT TEST DOUBLE"}
        for source, target in (("hi", "kn"), ("kn", "hi")):
            with self.subTest(source=source):
                status, stdout, stderr = self.run_cli(["--source", source, "--target", target, "--text", "TEST INPUT"])
                self.assertEqual(status, 0)
                self.assertEqual(stdout, "TEST DOUBLE ಕನ್ನಡ हिन्दी\n")
                metadata = json.loads(stderr)
                self.assertEqual(metadata["source"], source)
                self.assertEqual(metadata["target"], target)
                self.assertEqual(metadata["inference_seconds"], 0.25)
                self.assertEqual(metadata["load_seconds"], 1.5)

    @patch("bhasha_bridge.translate.IndicTrans2Translator")
    def test_unicode_utf8_file_and_options(self, factory):
        with TemporaryDirectory() as directory:
            path = Path(directory, "input.txt")
            path.write_text("ಇದು ಪರೀಕ್ಷೆ. हिन्दी", encoding="utf-8-sig")
            factory.return_value.translate_measured.return_value = TranslationResult("TEST DOUBLE", 0., 0.)
            factory.return_value.model_info.return_value = {}
            status, _, _ = self.run_cli([
                "--source", "kn", "--target", "hi", "--text-file", str(path),
                "--model-dir", directory, "--device", "cpu", "--trust-model-code",
            ])
            self.assertEqual(status, 0)
            self.assertEqual(factory.return_value.translate_measured.call_args.args[0], "ಇದು ಪರೀಕ್ಷೆ. हिन्दी")
            self.assertEqual(factory.call_args.args[0].model_dir, Path(directory))
            self.assertTrue(factory.call_args.args[0].trust_model_code)

    def test_unconfigured_model_and_empty_input_fail_with_no_stdout(self):
        with patch.dict("os.environ", {}, clear=True):
            for text, expected in (("test", 3), (" \t", 2)):
                with self.subTest(text=text):
                    status, stdout, stderr = self.run_cli(["--source", "hi", "--target", "kn", "--text", text])
                    self.assertEqual(status, expected)
                    self.assertEqual(stdout, "")
                    self.assertNotEqual(stderr, "")

    def test_invalid_same_language_and_unknown_language(self):
        status, stdout, _ = self.run_cli(["--source", "hi", "--target", "hi", "--text", "test"])
        self.assertEqual(status, 2)
        self.assertEqual(stdout, "")
        with self.assertRaises(SystemExit) as caught, redirect_stderr(io.StringIO()):
            main(["--source", "en", "--target", "kn", "--text", "test"])
        self.assertEqual(caught.exception.code, 2)

    @patch("bhasha_bridge.translate.IndicTrans2Translator")
    def test_provider_and_inference_errors_have_distinct_exit_codes(self, factory):
        for error, expected in ((ModelLoadingError("TEST LOAD ERROR"), 3),
                                (TranslationInferenceError("TEST INFERENCE ERROR"), 4),
                                (TranslationInputError("TEST INPUT ERROR"), 2)):
            with self.subTest(error=error):
                factory.return_value.translate_measured.side_effect = error
                status, stdout, _ = self.run_cli(["--source", "hi", "--target", "kn", "--text", "test"])
                self.assertEqual(status, expected)
                self.assertEqual(stdout, "")


if __name__ == "__main__":
    unittest.main()
