"""Reproducible corpus BLEU, chrF++, and provisional medical-term preservation metrics (R08)."""

from collections import Counter
import math
import unicodedata


def _normalize_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def _ngrams(seq, n: int) -> Counter:
    if len(seq) < n:
        return Counter()
    return Counter(tuple(seq[i:i + n]) for i in range(len(seq) - n + 1))


def corpus_bleu(references: list[str], hypotheses: list[str], *, max_order: int = 4) -> dict:
    """Compute corpus BLEU (0-100) with NFC whitespace tokenization and recorded signature."""
    if len(references) != len(hypotheses) or not references:
        raise ValueError("Nonempty matched reference and hypothesis lists are required")
    clip_counts = [0] * max_order
    total_counts = [0] * max_order
    ref_length = 0
    hyp_length = 0
    for ref, hyp in zip(references, hypotheses):
        r_toks = _normalize_text(ref).split()
        h_toks = _normalize_text(hyp).split()
        ref_length += len(r_toks)
        hyp_length += len(h_toks)
        for idx in range(max_order):
            n = idx + 1
            h_ng = _ngrams(h_toks, n)
            r_ng = _ngrams(r_toks, n)
            total_counts[idx] += sum(h_ng.values())
            for gram, count in h_ng.items():
                clip_counts[idx] += min(count, r_ng.get(gram, 0))

    if hyp_length == 0:
        score = 0.0
    else:
        active = [idx for idx in range(max_order) if total_counts[idx] > 0]
        if not active or clip_counts[0] == 0:
            score = 0.0
        else:
            precisions = []
            for idx in active:
                c, t = clip_counts[idx], total_counts[idx]
                precisions.append((c / t) if c > 0 else (1e-9 / max(t, 1)))
            geo_mean = math.exp(sum(math.log(p) for p in precisions) / len(precisions))
            bp = 1.0 if hyp_length > ref_length else math.exp(1.0 - (ref_length / max(hyp_length, 1)))
            score = 100.0 * bp * geo_mean

    return {
        "bleu": round(score, 4),
        "signature": f"BLEU|max_order={max_order}|norm=NFC|tok=whitespace|smooth=floor-1e-9",
        "hyp_words": hyp_length,
        "ref_words": ref_length,
        "items": len(references),
    }


def corpus_chrf(
    references: list[str],
    hypotheses: list[str],
    *,
    char_order: int = 6,
    word_order: int = 2,
    beta: float = 2.0,
) -> dict:
    """Compute corpus chrF++ (0-100) using Popovic (2017) character + word n-gram F-beta."""
    if len(references) != len(hypotheses) or not references:
        raise ValueError("Nonempty matched reference and hypothesis lists are required")
    scores = []
    for n in range(1, char_order + 1):
        matched = hyp_tot = ref_tot = 0
        for ref, hyp in zip(references, hypotheses):
            r_str = "".join(_normalize_text(ref).split())
            h_str = "".join(_normalize_text(hyp).split())
            h_ng, r_ng = _ngrams(h_str, n), _ngrams(r_str, n)
            hyp_tot += sum(h_ng.values())
            ref_tot += sum(r_ng.values())
            for gram, count in h_ng.items():
                matched += min(count, r_ng.get(gram, 0))
        if hyp_tot > 0 and ref_tot > 0:
            p = matched / hyp_tot
            r = matched / ref_tot
            denom = (beta * beta * p) + r
            scores.append(((1 + beta * beta) * p * r / denom) if denom > 0 else 0.0)
        elif hyp_tot > 0 or ref_tot > 0:
            scores.append(0.0)

    for n in range(1, word_order + 1):
        matched = hyp_tot = ref_tot = 0
        for ref, hyp in zip(references, hypotheses):
            r_toks = _normalize_text(ref).split()
            h_toks = _normalize_text(hyp).split()
            h_ng, r_ng = _ngrams(h_toks, n), _ngrams(r_toks, n)
            hyp_tot += sum(h_ng.values())
            ref_tot += sum(r_ng.values())
            for gram, count in h_ng.items():
                matched += min(count, r_ng.get(gram, 0))
        if hyp_tot > 0 and ref_tot > 0:
            p = matched / hyp_tot
            r = matched / ref_tot
            denom = (beta * beta * p) + r
            scores.append(((1 + beta * beta) * p * r / denom) if denom > 0 else 0.0)
        elif hyp_tot > 0 or ref_tot > 0:
            scores.append(0.0)

    score = 100.0 * (sum(scores) / len(scores)) if scores else 0.0
    return {
        "chrf_plus_plus": round(score, 4),
        "signature": f"chrF++|c={char_order}|w={word_order}|beta={beta}|norm=NFC|char_ws=removed",
        "items": len(references),
    }


def medical_term_preservation(source: str, target: str, direction, glossary, *, expected_concepts: list[str] | None = None) -> dict:
    """Measure matched concept retention from source (or explicit expected concepts) in target."""
    src_matches = glossary.match(source, direction.source.value)
    tgt_matches = glossary.match(target, direction.target.value)
    expected = set(expected_concepts) if expected_concepts is not None else {m.concept for m in src_matches}
    present = {m.concept for m in tgt_matches}
    hits = len(expected & present)
    total = len(expected)
    provisional = any(glossary.terms[c]["review_status"] != "reviewed" for c in expected if c in glossary.terms)
    return {
        "expected_concepts": sorted(expected),
        "preserved_concepts": sorted(expected & present),
        "missing_concepts": sorted(expected - present),
        "hits": hits,
        "total": total,
        "rate": (hits / total) if total else None,
        "glossary_version": glossary.version,
        "validation_status": "provisional" if provisional else "reviewed",
    }
