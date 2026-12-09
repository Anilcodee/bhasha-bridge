"""Lossless CSV review preparation and model-free warning replay over frozen outputs."""

from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path

from bhasha_bridge.contracts import Direction, Language
from bhasha_bridge.glossary import Glossary
from bhasha_bridge.safeguards import CHECKER_VERSION, check_consistency

RATINGS = ('semantic_correctness', 'terminology_correctness', 'negation_accuracy',
           'numeric_accuracy', 'error_category', 'severity', 'reviewer_notes',
           'warning_true_positives', 'warning_false_positives', 'missed_errors',
           'reference_translation', 'reviewer_id', 'reviewed_at')


def _matches_sha256(raw: bytes, recorded_hex: str) -> bool:
    """Accept exact or LF/CRLF line-ending-equivalent SHA-256 across Git checkouts."""
    if hashlib.sha256(raw).hexdigest() == recorded_hex:
        return True
    lf = raw.replace(b'\r\n', b'\n')
    return (
        hashlib.sha256(lf).hexdigest() == recorded_hex
        or hashlib.sha256(lf.replace(b'\n', b'\r\n')).hexdigest() == recorded_hex
    )


def build_review(dataset_path, results_path):
    dataset_path, results_path = Path(dataset_path), Path(results_path)
    dataset_bytes, result_bytes = dataset_path.read_bytes(), results_path.read_bytes()
    dataset, recorded = json.loads(dataset_bytes), json.loads(result_bytes)
    if not _matches_sha256(dataset_bytes, recorded['dataset_sha256']):
        raise ValueError('Dataset hash differs from the recorded evaluation')
    cases = dataset['cases']
    if not cases:
        raise ValueError('No cases available for review')
    case_map = {case['id']: case for case in cases}
    if len(case_map) != len(cases):
        raise ValueError('Duplicate dataset example ID')
    pairs = {}
    for record in recorded['results']:
        key = (record['id'], record['mode'])
        if key in pairs or key[0] not in case_map or key[1] not in ('baseline', 'glossary'):
            raise ValueError('Duplicate, unknown or invalid result key')
        case = case_map[key[0]]
        if any(record[k] != case[k] for k in ('source', 'target')) or record['input'] != case['text']:
            raise ValueError('Recorded input/direction differs from dataset')
        if not isinstance(record['result']['translation'], str) or not record['result']['translation'].strip():
            raise ValueError('Missing translation output')
        pairs[key] = record
    if set(pairs) != {(case['id'], mode) for case in cases for mode in ('baseline', 'glossary')}:
        raise ValueError('Every case requires exactly one real output in each mode')

    glossary = Glossary.load()
    glossary_path = Path(__file__).parents[1] / 'glossary/medical.v1.json'
    if not _matches_sha256(glossary_path.read_bytes(), recorded['glossary_sha256']):
        raise ValueError('Glossary differs from the frozen experiment; do not mix versions')
    rows, replay = [], []
    changed = []
    original_counts, current_counts = {}, {}
    for mode in ('baseline', 'glossary'):
        original_counts[mode], current_counts[mode] = Counter(), Counter()
    for case in cases:
        b, a = (pairs[(case['id'], mode)] for mode in ('baseline', 'glossary'))
        differs = b['result']['translation'] != a['result']['translation']
        if differs:
            changed.append(case['id'])
        row = dict(example_id=case['id'], source_language=case['source'], target_language=case['target'],
                   category=case['category'], source_text=case['text'], outputs_differ=str(differs).lower(),
                   clinical_concepts=json.dumps(case['concepts'], ensure_ascii=False),
                   expected_critical_information=json.dumps(case['expected_critical_information'], ensure_ascii=False),
                   source_review_status=case['clinical_review_status'],
                   available_reference_translation=case.get('reference_translation') or '', review_status='unreviewed',
                   preferred_mode='', comparison_notes='', checker_version=CHECKER_VERSION)
        for mode, record in (('baseline', b), ('glossary', a)):
            result = record['result']
            current = check_consistency(case['text'], result['translation'],
                                        Direction(Language(case['source']), Language(case['target'])), glossary)
            old_codes = Counter(w['code'] for w in result['warnings'])
            new_codes = Counter(w['code'] for w in current)
            original_counts[mode].update(old_codes)
            current_counts[mode].update(new_codes)
            row[mode+'_translation'] = result['translation']
            for field in ('matched_terms', 'warnings', 'assistance_changes'):
                row[mode+'_'+field] = json.dumps(result.get(field, []), ensure_ascii=False)
            row[mode+'_replayed_warnings'] = json.dumps(current, ensure_ascii=False)
            row[mode+'_target_matches'] = json.dumps(
                [vars(m) for m in glossary.match(result['translation'], case['target'])], ensure_ascii=False)
            row[mode+'_review_status'] = 'unreviewed'
            for rating in RATINGS:
                row[mode+'_'+rating] = ''
            replay.append(dict(example_id=case['id'], mode=mode, warnings=current,
                               added_codes=list((new_codes-old_codes).elements()),
                               removed_codes=list((old_codes-new_codes).elements())))
        rows.append(row)
    summary = dict(dataset_sha256=hashlib.sha256(dataset_bytes).hexdigest(),
                   recorded_results_sha256=hashlib.sha256(result_bytes).hexdigest(),
                   checker_version=CHECKER_VERSION, cases=len(rows), outputs=2*len(rows),
                   directions=dict(Counter(c['source']+'->'+c['target'] for c in cases)),
                   changed_output_count=len(changed), changed_example_ids=changed,
                   human_reviewed_cases=0, human_accuracy=None, warning_precision=None,
                   original_warning_counts={m:dict(c) for m,c in original_counts.items()},
                   replayed_warning_counts={m:dict(c) for m,c in current_counts.items()}, replay=replay)
    return rows, summary


def export_review(dataset_path, results_path, output_dir):
    rows, summary = build_review(dataset_path, results_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path, summary_path = output_dir/'translation_review.csv', output_dir/'analysis_summary.json'
    if csv_path.exists() or summary_path.exists():
        raise FileExistsError('Review export already exists; choose a new directory to preserve human edits')
    text = io.StringIO(newline='')
    writer = csv.DictWriter(text, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    # UTF-8 BOM preserves Hindi/Kannada when opened in Windows spreadsheet software.
    with csv_path.open('x', encoding='utf-8-sig', newline='') as stream:
        stream.write(text.getvalue())
    with summary_path.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    return csv_path, summary_path
