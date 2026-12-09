"""Model-free tests for R08 metrics (BLEU, chrF++, term preservation), R10 utterances, and R03 cascade evaluation."""

import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from bhasha_bridge.contracts import Direction, Language, SynthesizedAudio
from bhasha_bridge.evaluation.cascade import evaluate_manifest
from bhasha_bridge.evaluation.metrics import corpus_bleu, corpus_chrf, medical_term_preservation
from bhasha_bridge.evaluation.utterances import REQUIRED_FIELDS, load_utterances_csv, validate_utterance_records
from bhasha_bridge.glossary import Glossary
from bhasha_bridge.pipeline import TranslationPipeline
from bhasha_bridge.providers.indicconformer import AsrResult
from bhasha_bridge.providers.tts import TtsResult
from test_asr import tone


class EvaluationMetricsTests(unittest.TestCase):
    def test_bleu_and_chrf_identity_zero_and_unicode(self):
        refs = ["मुझे आज बुखार है।", "ನನಗೆ ಎರಡು ದಿನಗಳಿಂದ ಜ್ವರ ಇದೆ."]
        self.assertEqual(corpus_bleu(refs, refs)["bleu"], 100.0)
        self.assertEqual(corpus_chrf(refs, refs)["chrf_plus_plus"], 100.0)
        self.assertEqual(corpus_bleu(["एक दो तीन चार"], ["पांच छह सात आठ"])["bleu"], 0.0)
        self.assertEqual(corpus_chrf(["abc"], ["xyz"])["chrf_plus_plus"], 0.0)
        partial = corpus_chrf(["मुझे बुखार है"], ["मुझे आज बुखार है"])["chrf_plus_plus"]
        self.assertGreater(partial, 50.0)
        self.assertLess(partial, 100.0)
        with self.assertRaises(ValueError):
            corpus_bleu([], [])
        with self.assertRaises(ValueError):
            corpus_chrf(["a"], ["a", "b"])

    def test_medical_term_preservation_and_provisional_status(self):
        g = Glossary.load(Path(__file__).parents[1] / "src/bhasha_bridge/glossary/medical.v2.json")
        direction = Direction(Language.HINDI, Language.KANNADA)
        res = medical_term_preservation("मुझे fever और cough है।", "ನನಗೆ ಜ್ವರ ಇದೆ.", direction, g)
        self.assertEqual(res["expected_concepts"], ["cough", "fever"])
        self.assertEqual(res["preserved_concepts"], ["fever"])
        self.assertEqual(res["missing_concepts"], ["cough"])
        self.assertAlmostEqual(res["rate"], 0.5)
        self.assertEqual(res["validation_status"], "provisional")
        empty = medical_term_preservation("नमस्ते", "ನಮಸ್ಕಾರ", direction, g)
        self.assertIsNone(empty["rate"])


class UtteranceSchemaTests(unittest.TestCase):
    def test_template_header_and_record_validation(self):
        template = Path(__file__).parents[1] / "data/templates/utterances.csv"
        with template.open("r", encoding="utf-8") as stream:
            header = next(csv.reader(stream))
        self.assertEqual(tuple(header), REQUIRED_FIELDS)

        valid = {
            "audio_id": "test_01", "source_lang": "kn", "speaker_region": "Bengaluru",
            "verified_transcript": "ನನಗೆ ಜ್ವರ ಇದೆ.", "target_lang": "hi",
            "verified_translation": "मुझे बुखार है।", "clinical_category": "symptom",
        }
        validate_utterance_records([valid])
        for bad in (
            [],
            [{**valid, "target_lang": "kn"}],
            [{**valid, "verified_transcript": "  "}],
            [valid, valid],
            [{k: v for k, v in valid.items() if k != "clinical_category"}],
        ):
            with self.assertRaises(ValueError):
                validate_utterance_records(bad)

        with TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "utterances.csv"
            with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
                w = csv.DictWriter(stream, fieldnames=REQUIRED_FIELDS)
                w.writeheader()
                w.writerow(valid)
            loaded = load_utterances_csv(csv_path)
            self.assertEqual(len(loaded), 1)


class CascadeHarnessTests(unittest.TestCase):
    def test_paired_cascade_computes_all_metrics_with_and_without_references(self):
        with TemporaryDirectory() as tmp:
            wav = Path(tmp) / "clip.wav"
            wav.write_bytes(tone())
            records = [{
                "id": "clip_1", "language": "kn", "wav": str(wav),
                "reference": "ನನಗೆ fever ಇದೆ.", "reference_status": "verified",
                "reference_translation": "मुझे बुखार है।",
                "audio_provenance": "EXPLICIT TEST", "license_or_consent": "EXPLICIT TEST",
            }]
            asr = Mock()
            asr.transcribe_file.return_value = AsrResult("ನನಗೆ fever ಇದೆ.", 0.1, 0.2, 0.5, 0.01)
            mt = Mock(spec=["translate"])
            mt.translate.side_effect = ["मुझे फीवर है।", "मुझे बुखार है।"]
            tts = Mock()
            tts.synthesize_measured.return_value = TtsResult(SynthesizedAudio(b"RIFF", "audio/wav"), 0.05, 0.1, 0.4)
            v2 = Path(__file__).parents[1] / "src/bhasha_bridge/glossary/medical.v2.json"
            report = evaluate_manifest(records, Language.KANNADA, asr, TranslationPipeline(mt, v2), tts_provider=tts)
            agg = report["aggregate"]
            self.assertEqual(agg["asr"]["micro_wer"], 0.0)
            self.assertEqual(agg["arms"]["glossary"]["chrf_plus_plus"]["chrf_plus_plus"], 100.0)
            self.assertEqual(agg["arms"]["glossary"]["medical_term_preservation_rate"], 1.0)
            self.assertEqual(agg["arms"]["baseline"]["medical_term_preservation_rate"], 0.0)
            self.assertEqual(agg["arms"]["glossary"]["term_validation_status"], "provisional")

            # Without reference_translation, chrF++ and BLEU must stay None (never invented).
            del records[0]["reference_translation"]
            mt.translate.side_effect = ["मुझे फीवर है।", "मुझे बुखार है।"]
            no_ref = evaluate_manifest(records, Language.KANNADA, asr, TranslationPipeline(mt, v2))
            self.assertIsNone(no_ref["aggregate"]["arms"]["baseline"]["chrf_plus_plus"])
            self.assertIsNone(no_ref["aggregate"]["arms"]["baseline"]["bleu"])


if __name__ == "__main__":
    unittest.main()
