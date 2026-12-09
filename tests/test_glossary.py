import copy
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

from bhasha_bridge import create_app
from bhasha_bridge.contracts import Direction, Language
from bhasha_bridge.glossary import Glossary, GlossaryError, protect_exact, restore_exact
from bhasha_bridge.pipeline import TranslationPipeline
from bhasha_bridge.safeguards import check_consistency, quantities

HI_KN=Direction(Language.HINDI,Language.KANNADA)


class GlossaryTests(unittest.TestCase):
    def setUp(self):self.g=Glossary.load()

    def test_version_and_fifty_provisional_records(self):
        self.assertEqual(len(self.g.terms),50)
        self.assertTrue(all(t['review_status']=='provisional' for t in self.g.terms.values()))
        self.assertTrue(self.g.version)

    def test_v2_glossary_has_hundred_provisional_records_and_app_default(self):
        v2_path=Path(__file__).parents[1]/'src/bhasha_bridge/glossary/medical.v2.json'
        v2=Glossary.load(v2_path)
        self.assertEqual(len(v2.terms),100)
        self.assertEqual(v2.version,'0.2.0-candidate')
        self.assertTrue(all(t['review_status']=='provisional' for t in v2.terms.values()))
        p=Mock(spec=['translate']);p.translate.return_value='ನನಗೆ ರಕ್ತಹೀನತೆ ಇದೆ.'
        app=create_app({'TESTING':True,'MODEL_DIR':None,'TRANSLATOR':p})
        r=app.test_client().post('/api/translate',json=dict(source='hi',target='kn',text='मुझे anemia है।',mode='glossary'))
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json['glossary_version'],'0.2.0-candidate')
        self.assertEqual([m['concept'] for m in r.json['matched_terms']],['anemia'])

    def test_transliterated_mmhg_and_plural_tablet_units_recognized(self):
        v2=Glossary.load(Path(__file__).parents[1]/'src/bhasha_bridge/glossary/medical.v2.json')
        self.assertEqual(check_consistency('blood pressure 120/80 mmHg','ರಕ್ತದೊತ್ತಡ 120/80 ಎಂಎಂಎಚ್ಜಿ ಇದೆ.',HI_KN,v2),[])
        self.assertEqual(check_consistency('1 tablet','1 ಮಾತ್ರೆಗಳು',HI_KN,v2),[])
        codes={w['code'] for w in check_consistency('1 tablet','1 ಮಾತ್ರೆಗಳು',HI_KN,self.g)}
        self.assertNotIn('unit_tablet_mismatch',codes)

    def test_invalid_schema_and_duplicate_fail(self):
        path=Path(__file__).parents[1]/'src/bhasha_bridge/glossary/medical.v1.json'
        doc=json.loads(path.read_text(encoding='utf-8'))
        for mutation in ('duplicate','empty_alias','bad_rule','no_provenance','bad_version'):
            bad=copy.deepcopy(doc)
            if mutation=='duplicate':bad['terms'].append(bad['terms'][0])
            elif mutation=='empty_alias':bad['terms'][0]['aliases']['kn']=['']
            elif mutation=='bad_rule':bad['terms'][0]['rule']='invent'
            elif mutation=='no_provenance':del bad['terms'][0]['provenance']
            else:bad['schema_version']=99
            with self.subTest(mutation=mutation),self.assertRaises(GlossaryError):Glossary(bad)
        with self.assertRaises(GlossaryError):Glossary.load('nonexistent.json')

    def test_hindi_kannada_marks_and_explicit_inflections(self):
        self.assertIn('fever',{m.concept for m in self.g.match('मुझे बुखार है।','hi')})
        self.assertIn('fever',{m.concept for m in self.g.match('ನನಗೆ ಜ್ವರವಿಲ್ಲ.','kn')})
        self.assertNotIn('pain',{m.concept for m in self.g.match('painkiller','hi')})
        self.assertNotIn('fever',{m.concept for m in self.g.match('बुखारों','hi')})
        self.assertNotIn('fever',{m.concept for m in self.g.match('ಜ್ವರದಂತಿಲ್ಲ','kn')})

    def test_longest_match_and_nonoverlap(self):
        matches=self.g.match('stomach pain और pain','hi')
        self.assertEqual([m.concept for m in matches],['stomach_pain','pain'])
        self.assertEqual([m.text for m in matches],['stomach pain','pain'])

    def test_code_mixed_normalization_does_not_change_quantities_or_negation(self):
        text='मुझे fever नहीं है। paracetamol 500 mg और 1 tablet'
        prepared,matches,changes=self.g.assist(text,'hi')
        self.assertIn('बुखार',prepared);self.assertIn('गोली',prepared)
        self.assertIn('नहीं',prepared);self.assertIn('paracetamol 500 mg',prepared)
        self.assertEqual([q['value'] for q in quantities(text)],[q['value'] for q in quantities(prepared)])
        self.assertTrue(changes)
        self.assertEqual(self.g.assist('ನನಗೆ ಜ್ವರವಿಲ್ಲ.','kn')[0],'ನನಗೆ ಜ್ವರವಿಲ್ಲ.')

    def test_placeholders_roundtrip_collision_and_corruption(self):
        text='ORS और CBC'
        protected,mapping=protect_exact(text,self.g.match(text,'hi'))
        self.assertEqual(restore_exact(protected,mapping),text)
        for corrupted in (protected.replace('BBTERM','BB TERM'),protected+next(iter(mapping)),'BBTERM9999ZZ'):
            with self.subTest(corrupted=corrupted),self.assertRaises(GlossaryError):restore_exact(corrupted,mapping)
        with self.assertRaises(GlossaryError):protect_exact('BBTERM0000ZZ',[])

    def test_baseline_unchanged_and_same_provider(self):
        provider=Mock(spec=['translate']);provider.translate.return_value='ನನಗೆ ಜ್ವರವಿಲ್ಲ.'
        p=TranslationPipeline(provider)
        p.run('मुझे fever नहीं है।',HI_KN,'baseline')
        self.assertEqual(provider.translate.call_args.args[0],'मुझे fever नहीं है।')
        result=p.run('मुझे fever नहीं है।',HI_KN,'glossary')
        self.assertEqual(provider.translate.call_args.args[0],'मुझे बुखार नहीं है।')
        self.assertIs(p.provider,provider);self.assertTrue(result['requires_human_review'])
        self.assertEqual(result['review_status'],'unreviewed')

    def test_numbers_decimal_unicode_and_reordering(self):
        q=quantities('२.५ mg ಮತ್ತು ೩ ml')
        self.assertEqual([x['value'] for x in q],['2.5','3'])
        warnings=check_consistency('1 tablet 2 बार','2 ಬಾರಿ 1 tablet',HI_KN,self.g)
        self.assertNotIn('quantity_mismatch',{w['code'] for w in warnings})
        warnings=check_consistency('500 mg','50 ml',HI_KN,self.g)
        self.assertIn('quantity_mismatch',{w['code'] for w in warnings})
        self.assertIn('unit_mg_mismatch',{w['code'] for w in warnings})

    def test_negation_allergy_medication_omission_and_introduction(self):
        warnings=check_consistency('penicillin allergy नहीं है','500 mg',HI_KN,self.g)
        codes={w['code'] for w in warnings}
        self.assertTrue({'medication_mismatch','allergy_mismatch','negation_mismatch','quantity_mismatch'}<=codes)
        for w in warnings:
            self.assertIn('source_spans',w);self.assertIn('target_spans',w);self.assertTrue(w['requires_human_review'])
        warnings=check_consistency('test','insulin',HI_KN,self.g)
        self.assertIn('medication_mismatch',{w['code'] for w in warnings})

    def test_frequency_duration_and_no_repair(self):
        p=Mock(spec=['translate']);p.translate.return_value='test'
        result=TranslationPipeline(p).run('3 दिन 2 बार',HI_KN)
        self.assertEqual(result['translation'],'test')
        self.assertIn('duration_mismatch',{w['code'] for w in result['warnings']})
        self.assertIn('frequency_mismatch',{w['code'] for w in result['warnings']})

    def test_exact_abbreviation_change_is_warned(self):
        codes={w['code'] for w in check_consistency('ORS','ಓಆರ್ಎಸ್',HI_KN,self.g)}
        self.assertIn('exact_term_changed',codes)

    def test_api_modes_and_glossary_failure(self):
        p=Mock(spec=['translate']);p.translate.return_value='ನನಗೆ ಜ್ವರವಿಲ್ಲ.'
        app=create_app({'TESTING':True,'MODEL_DIR':None,'TRANSLATOR':p})
        client=app.test_client()
        for mode in ('baseline','glossary'):
            r=client.post('/api/translate',json=dict(source='hi',target='kn',text='मुझे fever नहीं है।',mode=mode))
            self.assertEqual(r.status_code,200);self.assertEqual(r.json['mode'],mode)
            self.assertTrue(r.json['requires_human_review']);self.assertIn('warnings',r.json)
        app.extensions['translation_pipeline']._glossary=None
        app.extensions['translation_pipeline'].glossary_path='absent.json'
        r=client.post('/api/translate',json=dict(source='hi',target='kn',text='fever',mode='glossary'))
        self.assertEqual(r.status_code,422);self.assertEqual(r.json['error']['code'],'glossary_failed')
        self.assertNotIn('translation',r.json)
        r=client.post('/api/translate',json=dict(source='hi',target='kn',text='fever'))
        self.assertEqual(r.status_code,200);self.assertEqual(r.json['warnings'][0]['code'],'safeguards_unavailable')


if __name__=='__main__':unittest.main()
