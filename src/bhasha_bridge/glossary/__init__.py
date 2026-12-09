"""Versioned provisional terminology, Unicode matching and explicit protection errors."""

from dataclasses import dataclass, asdict
import json
from pathlib import Path
import re
import unicodedata


class GlossaryError(ValueError):
    pass


@dataclass(frozen=True)
class Match:
    concept: str
    start: int
    end: int
    text: str
    review_status: str


def word_character(c):
    return bool(c) and (unicodedata.category(c)[0] in 'LNM' or c == '_')


class Glossary:
    def __init__(self, document):
        if not isinstance(document, dict) or document.get('schema_version') != 1 or not isinstance(document.get('version'), str):
            raise GlossaryError('Invalid glossary version/schema')
        self.version = document['version']
        self.terms = {}
        if not isinstance(document.get('terms'), list) or not document['terms']:
            raise GlossaryError('Glossary terms required')
        for t in document['terms']:
            try:
                if t['id'] in self.terms or not isinstance(t['id'], str):
                    raise ValueError()
                if t['rule'] not in ('translate', 'transliterate', 'exact') or t['review_status'] not in ('provisional', 'reviewed'):
                    raise ValueError()
                for lang in ('hi', 'kn'):
                    if not isinstance(t['preferred'][lang], str) or not t['preferred'][lang].strip():
                        raise ValueError()
                for lang in ('en', 'hi', 'kn'):
                    if not isinstance(t['aliases'][lang], list) or not t['aliases'][lang] or any(not isinstance(a, str) or not a.strip() for a in t['aliases'][lang]):
                        raise ValueError()
                if not t['category'] or not isinstance(t['provenance'], dict) or not t['english'] or not t['match_rule']:
                    raise ValueError()
            except (KeyError, TypeError, ValueError) as exc:
                raise GlossaryError('Invalid term record') from exc
            self.terms[t['id']] = t

    @classmethod
    def load(cls, path=None):
        try:
            return cls(json.loads(Path(path or Path(__file__).with_name('medical.v1.json')).read_text(encoding='utf-8')))
        except (OSError, ValueError) as exc:
            raise GlossaryError('Glossary could not be loaded/validated') from exc

    def match(self, text, language):
        candidates = []
        for t in self.terms.values():
            for alias in set(t['aliases'][language] + t['aliases']['en']):
                for m in re.finditer(re.escape(alias), text, re.IGNORECASE):
                    if (m.start() and word_character(text[m.start()-1])) or (m.end()<len(text) and word_character(text[m.end()])):
                        continue
                    candidates.append(Match(t['id'], m.start(), m.end(), m.group(), t['review_status']))
        selected = []
        for m in sorted(candidates, key=lambda x: (-(x.end-x.start), x.start, x.concept)):
            if not any(m.start < n.end and n.start < m.end for n in selected):
                selected.append(m)
        return sorted(selected, key=lambda x: x.start)

    def assist(self, text, language):
        """Normalize English aliases only; never replace negated/inflected native spans."""
        matches = self.match(text, language)
        replacements = []
        for m in matches:
            t = self.terms[m.concept]
            if m.text.casefold() not in [a.casefold() for a in t['aliases']['en']]:
                continue
            # Medicines use the canonical English identity, not unverified target spelling.
            replacement = t['english'] if t['rule'] in ('exact', 'transliterate') else t['preferred'][language]
            if replacement != m.text:
                replacements.append((m, replacement))
        for m, replacement in reversed(replacements):
            text = text[:m.start]+replacement+text[m.end:]
        return text, matches, [{'span': asdict(m), 'replacement': value} for m, value in replacements]


def protect_exact(text, matches):
    if 'BBTERM' in text:
        raise GlossaryError('Reserved placeholder collision')
    mapping = {}
    for index, m in reversed(list(enumerate(matches))):
        token = f'BBTERM{index:04d}ZZ'
        mapping[token] = m.text
        text = text[:m.start]+token+text[m.end:]
    return text, mapping


def restore_exact(text, mapping):
    if any(text.count(token) != 1 for token in mapping) or set(re.findall(r'BBTERM\d+ZZ', text)) != set(mapping):
        raise GlossaryError('Placeholder lost, duplicated or corrupted; translation rejected')
    for token, value in mapping.items():
        text = text.replace(token, value)
    if 'BBTERM' in text:
        raise GlossaryError('Residual corrupted placeholder')
    return text
