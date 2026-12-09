"""Reference-based edit rates; no reference or clinical judgment is generated."""
import unicodedata


def validate_manifest(records,language):
    """Require actual reference/provenance records; never promote draft recording kits."""
    if not isinstance(records,list) or not records:raise ValueError('A nonempty actual reference manifest is required')
    seen=set()
    for row in records:
        if (not isinstance(row,dict) or not isinstance(row.get('id'),str) or not row['id'].strip() or row['id'] in seen or
            row.get('language')!=language or row.get('reference_status')!='verified' or
            any(not isinstance(row.get(key),str) or not row[key].strip() for key in
                ('wav','reference','audio_provenance','license_or_consent'))):
            raise ValueError('Each unique reference requires the selected language, actual WAV, verified transcript, provenance and license/consent')
        seen.add(row['id'])


def normalize(text):
    """NFC, Unicode casefold and whitespace collapse only; preserve digits/punctuation/marks."""
    return ' '.join(unicodedata.normalize('NFC',text).casefold().split())


def edit_distance(reference,hypothesis):
    previous=list(range(len(hypothesis)+1))
    for i,a in enumerate(reference,1):
        current=[i]
        for j,b in enumerate(hypothesis,1):
            current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(a!=b)))
        previous=current
    return previous[-1]


def error_rates(reference,hypothesis):
    if not isinstance(reference,str) or not reference.strip():
        raise ValueError('An actual nonempty reference transcript is required')
    if not isinstance(hypothesis,str):raise ValueError('Hypothesis must be a string')
    r,h=normalize(reference),normalize(hypothesis)
    rw,hw=r.split(),h.split()
    rc,hc=''.join(r.split()),''.join(h.split())
    we,ce=edit_distance(rw,hw),edit_distance(rc,hc)
    return dict(wer=we/len(rw),cer=ce/len(rc),word_errors=we,reference_words=len(rw),
                character_errors=ce,reference_characters=len(rc),
                normalization='NFC + casefold + whitespace collapse; CER excludes whitespace; punctuation and combining marks retained')
