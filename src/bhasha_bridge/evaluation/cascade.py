"""Paired control vs. proposed cascade evaluation harness (R03, R08)."""

import hashlib
from pathlib import Path
from time import perf_counter

from bhasha_bridge.contracts import Direction, Language
from bhasha_bridge.evaluation.asr import error_rates, validate_manifest
from bhasha_bridge.evaluation.metrics import corpus_bleu, corpus_chrf, medical_term_preservation
from bhasha_bridge.pipeline import TranslationPipeline


def evaluate_manifest(
    records: list[dict],
    language: Language,
    asr_provider,
    pipeline: TranslationPipeline,
    *,
    tts_provider=None,
    manifest_dir: Path | None = None,
) -> dict:
    """Run paired baseline control vs. glossary-protected cascade over verified audio records."""
    validate_manifest(records, language.value)
    target_lang = Language.HINDI if language == Language.KANNADA else Language.KANNADA
    direction = Direction(language, target_lang)

    results = []
    asr_word_err = asr_word_den = asr_char_err = asr_char_den = 0

    for row in records:
        wav_path = Path(row["wav"])
        if not wav_path.is_absolute() and manifest_dir is not None:
            wav_path = manifest_dir / wav_path
        if row.get("sha256") and hashlib.sha256(wav_path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"WAV checksum mismatch for {row['id']}")

        asr_start = perf_counter()
        asr_res = asr_provider.transcribe_file(wav_path)
        asr_wall = perf_counter() - asr_start
        asr_err = error_rates(row["reference"], asr_res.text)
        asr_word_err += asr_err["word_errors"]
        asr_word_den += asr_err["reference_words"]
        asr_char_err += asr_err["character_errors"]
        asr_char_den += asr_err["reference_characters"]

        arms = {}
        expected_concepts = row.get("expected_concepts")
        for mode in ("baseline", "glossary"):
            arm_start = perf_counter()
            mt_out = pipeline.run(asr_res.text, direction, mode)
            mt_wall = perf_counter() - arm_start
            preservation = medical_term_preservation(
                asr_res.text, mt_out["translation"], direction, pipeline.glossary,
                expected_concepts=expected_concepts,
            )
            tts_info = None
            tts_wall = 0.0
            if tts_provider is not None:
                t_start = perf_counter()
                tts_res = tts_provider.synthesize_measured(mt_out["translation"], target_lang)
                tts_wall = perf_counter() - t_start
                tts_info = {
                    "load_seconds": tts_res.load_seconds,
                    "inference_seconds": tts_res.inference_seconds,
                    "audio_seconds": tts_res.audio_seconds,
                    "bytes": len(tts_res.audio.content),
                }
            arms[mode] = {
                "translation": mt_out["translation"],
                "warnings": mt_out["warnings"],
                "warning_count": len(mt_out["warnings"]),
                "matched_terms": mt_out["matched_terms"],
                "assistance_changes": mt_out["assistance_changes"],
                "term_preservation": preservation,
                "mt_timing": mt_out["timing"],
                "tts": tts_info,
                "cascade_model_wall_seconds": asr_wall + mt_wall + tts_wall,
            }

        results.append({
            "id": row["id"],
            "language": language.value,
            "target": target_lang.value,
            "reference_transcript": row["reference"],
            "reference_translation": row.get("reference_translation"),
            "asr_transcript": asr_res.text,
            "asr_timing": {
                "load_seconds": asr_res.load_seconds,
                "inference_seconds": asr_res.inference_seconds,
                "preprocessing_seconds": asr_res.preprocessing_seconds,
                "wall_seconds": asr_wall,
            },
            "asr_errors": asr_err,
            "arms": arms,
        })

    ref_translations = [r["reference_translation"] for r in results if isinstance(r.get("reference_translation"), str) and r["reference_translation"].strip()]
    has_all_refs = len(ref_translations) == len(results)
    aggregate = {
        "items": len(results),
        "direction": f"{language.value}->{target_lang.value}",
        "asr": {
            "micro_wer": asr_word_err / asr_word_den if asr_word_den else None,
            "micro_cer": asr_char_err / asr_char_den if asr_char_den else None,
            "reference_words": asr_word_den,
            "reference_characters": asr_char_den,
        },
        "arms": {},
    }
    for mode in ("baseline", "glossary"):
        hyps = [r["arms"][mode]["translation"] for r in results]
        term_hits = sum(r["arms"][mode]["term_preservation"]["hits"] for r in results)
        term_total = sum(r["arms"][mode]["term_preservation"]["total"] for r in results)
        mean_wall = sum(r["arms"][mode]["cascade_model_wall_seconds"] for r in results) / len(results)
        aggregate["arms"][mode] = {
            "chrf_plus_plus": corpus_chrf(ref_translations, hyps) if has_all_refs else None,
            "bleu": corpus_bleu(ref_translations, hyps) if has_all_refs else None,
            "reference_coverage": f"{len(ref_translations)}/{len(results)}",
            "medical_term_preservation_rate": (term_hits / term_total) if term_total else None,
            "term_hits": term_hits,
            "term_total": term_total,
            "term_validation_status": "provisional" if any(t["review_status"] != "reviewed" for t in pipeline.glossary.terms.values()) else "reviewed",
            "total_warnings": sum(r["arms"][mode]["warning_count"] for r in results),
            "mean_model_wall_seconds": round(mean_wall, 4),
            "human_confirmation_time": "excluded (offline paired comparison)",
        }

    return {"aggregate": aggregate, "results": results}
