"""Heuristic surface consistency checks, never a clinical validator or text repair."""

from collections import Counter
import re
import unicodedata
from bhasha_bridge.glossary import word_character

CHECKER_VERSION = '2.6.0'

NUMBERS = {'one':'1','two':'2','three':'3','five':'5','एक':'1','दो':'2','तीन':'3','पांच':'5','पाँच':'5',
           'ಒಂದು':'1','ಎರಡು':'2','ಮೂರು':'3','ಐದು':'5'}
PATTERNS = {
    'negation': r'नहीं|मत|बिना|ಇಲ್ಲ|ಅಲ್ಲ|ಬೇಡ|ವಿಲ್ಲ|ದಿಲ್ಲ|\bno\b|\bnot\b|\bwithout\b',
    'allergy': r'एलर्जी|ಅಲರ್ಜಿ|\ballerg(?:y|ic)\b',
    'duration': r'दिन|ದಿನ|\bdays?\b|सप्ताह|ವಾರ|\bweeks?\b|महीन|ತಿಂಗಳ|\bmonths?\b',
    'frequency': r'बार|ಬಾರಿ|\btimes?\b|\bdaily\b|रोज|ಪ್ರತಿದಿನ',
}
UNITS = {'mg':r'\bmg\b|मिलीग्राम|मि\.?\s*ग्रा\.?|ಮಿ\.?\s*ಗ್ರಾ\.?',
         'ml':r'\bml\b|मिलीलीटर|ಮಿಲಿ(?:ಲೀಟರ್)?|ಎಂಎಲ್|एमएल', 'g':r'\bg\b|(?<!मिली)ग्राम|ಗ್ರಾಂ',
         'tablet':r'\btablets?\b|गोली|गोलियां|गोलियाँ|टैबलेट|ಮಾತ್ರೆ(?:ಗಳು)?|ಟ್ಯಾಬ್ಲೆಟ್',
         'mmhg':r'\bmmHg\b|ಎಂ\.?\s*ಎಂ\.?\s*ಎಚ್\.?\s*ಜಿ\.?|एम\.?\s*एम\.?\s*एच\.?\s*जी\.?',
         'percent':r'%|प्रतिशत|ಶೇಕಡಾ'}


def spans(text, pattern):
    return [{'start': m.start(), 'end': m.end(), 'text': m.group()} for m in re.finditer(pattern,text,re.I)]


def negation_spans(text):
    found = spans(text, PATTERNS['negation'])
    for m in re.finditer('न', text):
        if ((m.start() and word_character(text[m.start()-1])) or
                (m.end()<len(text) and word_character(text[m.end()]))):
            continue
        found.append({'start':m.start(),'end':m.end(),'text':m.group()})
    return sorted(found, key=lambda item: item['start'])


def quantities(text):
    values = []
    for m in re.finditer(r'\d+(?:\.\d+)?', text):
        value = ''.join(str(unicodedata.digit(c)) if c.isdigit() else c for c in m.group())
        values.append({'start':m.start(),'end':m.end(),'text':m.group(),'value':value})
    for word, value in NUMBERS.items():
        for m in re.finditer(re.escape(word),text,re.I):
            if ((m.start() and word_character(text[m.start()-1])) or
                    (m.end()<len(text) and word_character(text[m.end()]))):
                continue
            values.append({'start':m.start(),'end':m.end(),'text':m.group(),'value':value})
    return values


def check_consistency(source, target, direction, glossary):
    warnings = []
    def warn(code, message, src, tgt):
        warnings.append(dict(code=code,message=message,source_spans=src,target_spans=tgt,requires_human_review=True))
    a,b=quantities(source),quantities(target)
    if Counter(x['value'] for x in a)!=Counter(x['value'] for x in b):
        warn('quantity_mismatch','Numeric surface values differ; number words or relations may be unsupported.',a,b)
    for name, pattern in {**PATTERNS, **{'unit_'+k:v for k,v in UNITS.items()}}.items():
        detector = negation_spans if name == 'negation' else lambda text: spans(text, pattern)
        a,b=detector(source),detector(target)
        if bool(a)!=bool(b):
            warn(name+'_mismatch','Possible omitted or introduced '+name+' expression; verify context and scope.',a,b)
    src=glossary.match(source,direction.source.value)
    tgt=glossary.match(target,direction.target.value)
    for m in src:
        if glossary.terms[m.concept]['rule']=='exact' and m.text not in target:
            warn('exact_term_changed','Exact-preservation candidate changed; no automatic repair was made.',[vars(m)],
                 [vars(n) for n in tgt if n.concept==m.concept])
    for concept in sorted({m.concept for m in src}^{m.concept for m in tgt}):
        term=glossary.terms[concept]
        a=[vars(m) for m in src if m.concept==concept];b=[vars(m) for m in tgt if m.concept==concept]
        warn('medication_mismatch' if term['category']=='medication' else 'concept_mismatch',
             f'Possible omitted/introduced concept: {concept}. Alias coverage is provisional.',a,b)
    # Surface artifacts require review, not guessed restoration of generated text.
    markers=spans(target,r'<[^<>\n]{1,80}>|BB\s*TERM\w*')
    if markers:
        warn('unresolved_marker','Possible unresolved model/protection marker. Do not infer its intended value.',[],markers)
    a,b=negation_spans(source),negation_spans(target)
    if a and b and len(a)!=len(b):
        warn('negation_count_mismatch','Negation marker counts differ; scope or idiomatic wording needs bilingual review.',a,b)
    # Explicitly do not infer safety from an empty warnings list.
    return warnings
