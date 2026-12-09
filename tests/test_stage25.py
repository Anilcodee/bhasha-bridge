import copy
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from bhasha_bridge.contracts import Direction, Language
from bhasha_bridge.evaluation.review import RATINGS, build_review, export_review
from bhasha_bridge.glossary import Glossary
from bhasha_bridge.pipeline import TranslationPipeline
from bhasha_bridge.safeguards import check_consistency, negation_spans, quantities

ROOT=Path(__file__).parents[1]
DATA=ROOT/'data/evaluation/stage2.v1.json'
RESULTS=ROOT/'docs/verification/STAGE2_PAIRED_2026-11-22.json'
HI_KN=Direction(Language.HINDI,Language.KANNADA)


class Stage25RegressionTests(unittest.TestCase):
    def setUp(self):self.g=Glossary.load()

    def test_vomiting_outputs_flag_missing_alias_without_repair(self):
        records=json.loads(RESULTS.read_text(encoding='utf-8'))['results']
        for r in [r for r in records if r['id']=='hi_06']:
            provider=Mock(spec=['translate']);provider.translate.return_value=r['result']['translation']
            result=TranslationPipeline(provider).run(r['input'],HI_KN,r['mode'])
            self.assertEqual(result['translation'],r['result']['translation'])
            self.assertTrue(any('vomiting' in w['message'] for w in result['warnings']))

    def test_recorded_internal_marker_has_its_own_span_warning(self):
        target='ನನ್ನ ರಕ್ತದೊತ್ತಡವು <ಐ. ಡಿ. 1> ಎಂ. ಎಂ. ಎಚ್. ಜಿ. ಆಗಿದೆ.'
        warnings=check_consistency('blood pressure 120/80 mmHg',target,HI_KN,self.g)
        marker=next(w for w in warnings if w['code']=='unresolved_marker')
        span=marker['target_spans'][0]
        self.assertEqual(target[span['start']:span['end']],'<ಐ. ಡಿ. 1>')
        self.assertIn('quantity_mismatch',{w['code'] for w in warnings})

    def test_standalone_hindi_na_detected_without_matching_namaste(self):
        direction=Direction(Language.KANNADA,Language.HINDI)
        warnings=check_consistency('ಔಷಧವನ್ನು ಬದಲಾಯಿಸಬೇಡಿ.','दवा को न बदलें।',direction,self.g)
        self.assertNotIn('negation_mismatch',{w['code'] for w in warnings})
        warnings=check_consistency('ಔಷಧವನ್ನು ಬದಲಾಯಿಸಬೇಡಿ.','नमस्ते',direction,self.g)
        self.assertIn('negation_mismatch',{w['code'] for w in warnings})

    def test_kannada_dilla_marker_coverage(self):
        warnings=check_consistency('नहीं','ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ.',HI_KN,self.g)
        self.assertNotIn('negation_mismatch',{w['code'] for w in warnings})

    def test_count_gap_warns_when_both_sides_have_negation(self):
        warnings=check_consistency('नहीं और नहीं','ಇಲ್ಲ',HI_KN,self.g)
        self.assertIn('negation_count_mismatch',{w['code'] for w in warnings})

    def test_number_words_do_not_match_before_combining_marks(self):
        self.assertEqual(quantities('एकीकरण'),[])
        self.assertEqual([q['value'] for q in quantities('एक गोली')],['1'])

    def test_na_does_not_match_native_word_with_combining_mark(self):
        for text in ('नाम', 'नहीं', 'गोली लें।', 'आज मौसम अच्छा है।'):
            count=len(negation_spans(text))
            self.assertEqual(count,1 if text=='नहीं' else 0,text)

    def test_review_export_roundtrips_all_outputs_and_blank_judgments(self):
        rows,summary=build_review(DATA,RESULTS)
        self.assertEqual(len(rows),40);self.assertEqual(summary['outputs'],80)
        self.assertEqual(summary['human_reviewed_cases'],0)
        self.assertIsNone(summary['warning_precision'])
        for row in rows:
            self.assertEqual(row['review_status'],'unreviewed')
            for mode in ('baseline','glossary'):
                self.assertEqual(row[mode+'_review_status'],'unreviewed')
                for field in RATINGS:self.assertEqual(row[mode+'_'+field],'')
                json.loads(row[mode+'_warnings'])
        with TemporaryDirectory() as temp:
            csv_path,_=export_review(DATA,RESULTS,temp)
            with csv_path.open(encoding='utf-8-sig',newline='') as stream:
                read=list(csv.DictReader(stream))
            self.assertEqual(read,rows)
            before=csv_path.read_bytes()
            with self.assertRaises(FileExistsError):export_review(DATA,RESULTS,temp)
            self.assertEqual(csv_path.read_bytes(),before)

    def test_export_rejects_missing_duplicate_or_mismatched_evidence(self):
        original=json.loads(RESULTS.read_text(encoding='utf-8'))
        for mutation in ('missing','duplicate','text','hash'):
            bad=copy.deepcopy(original)
            if mutation=='missing':bad['results'].pop()
            elif mutation=='duplicate':bad['results'].append(bad['results'][0])
            elif mutation=='text':bad['results'][0]['input']='unrelated'
            else:bad['dataset_sha256']='wrong'
            with self.subTest(mutation=mutation),TemporaryDirectory() as temp:
                path=Path(temp)/'results.json';path.write_text(json.dumps(bad),encoding='utf-8')
                with self.assertRaises(ValueError):build_review(DATA,path)

    def test_build_review_accepts_lf_checked_out_dataset_and_rejects_content_edit(self):
        with TemporaryDirectory() as temp:
            lf_data=Path(temp)/'stage2.v1.json'
            raw_lf=DATA.read_bytes().replace(b'\r\n',b'\n')
            lf_data.write_bytes(raw_lf)
            rows,summary=build_review(lf_data,RESULTS)
            self.assertEqual(len(rows),40);self.assertEqual(summary['outputs'],80)
            edited=Path(temp)/'edited.json'
            edited.write_bytes(raw_lf.replace(b'fever',b'Fever',1))
            with self.assertRaises(ValueError):build_review(edited,RESULTS)


if __name__=='__main__':unittest.main()
