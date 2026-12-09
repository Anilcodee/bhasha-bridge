"""R10 metadata validation for custom fictional utterances (structural check only)."""

import csv
from pathlib import Path

REQUIRED_FIELDS = (
    "audio_id",
    "source_lang",
    "speaker_region",
    "verified_transcript",
    "target_lang",
    "verified_translation",
    "clinical_category",
)


def validate_utterance_records(records: list[dict]) -> None:
    """Validate the seven deck-defined R10 metadata fields and opposite hi/kn directions."""
    if not isinstance(records, list) or not records:
        raise ValueError("A nonempty list of custom utterance metadata rows is required")
    seen = set()
    for row in records:
        if not isinstance(row, dict):
            raise ValueError("Each utterance record must be an object")
        extra = set(row) - set(REQUIRED_FIELDS)
        missing = set(REQUIRED_FIELDS) - set(row)
        if missing or extra:
            raise ValueError(f"Record keys must match the seven R10 fields; missing={sorted(missing)}, extra={sorted(extra)}")
        for field in REQUIRED_FIELDS:
            val = row.get(field)
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"Field '{field}' must be a nonempty string")
        pair = (row["source_lang"], row["target_lang"])
        if pair not in (("hi", "kn"), ("kn", "hi")):
            raise ValueError("Utterances must use explicit opposite Hindi/Kannada directions")
        if row["audio_id"] in seen:
            raise ValueError(f"Duplicate audio_id: {row['audio_id']}")
        seen.add(row["audio_id"])


def load_utterances_csv(path: Path) -> list[dict]:
    path = Path(path)
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    validate_utterance_records(rows)
    return rows
