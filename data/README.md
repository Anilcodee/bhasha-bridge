# Data workspace

Only fictional clinical scenarios are permitted for the custom ASHA set (R09-R10). Obtain explicit speaker consent and native verification before collecting/using references. No real patient records belong here.

- `templates/utterances.csv` contains the seven exact deck-defined metadata column names and no records.
- `schemas/utterance.schema.json` proposes structural validation: nonempty strings and explicit opposite Hindi/Kannada language codes. It cannot establish speaker consent or translation correctness. A validator is not implemented in this scaffold.
- `templates/glossary.csv` is a proposed engineering header, not a deck-defined schema or a curated glossary. `verification_status` must stay unverified until human review; determine provenance/verification tracking under Q03.
- Keep local audio under ignored `data/raw/`, processed artifacts under `data/processed/`, and consent evidence under `data/consent/` or an agreed external location. Never commit them. Ignore rules are a convenience, not proof that an artifact is appropriate to publish.

Suggested custom categories from p.6 are symptom/duration, code-mixed vitals, medication dosage and follow-up inquiry. The slide's Kannada samples are still to verify. Empty templates deliberately avoid treating these examples as ground truth. Dataset access, split, consent and verification procedures remain open decisions in the spec.
