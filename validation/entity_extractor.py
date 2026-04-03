"""
Step 6.1 — Entity Extraction
Uses SciSpaCy (en_core_sci_md) for biomedical NER + regex for numeric values.
Falls back to regex-only if SciSpaCy is not installed.
"""
import re
import sys
from pathlib import Path
from typing import List, Dict, Any

sys.path.insert(0, str(Path(__file__).parent.parent))
import config


# Regex for numeric value + unit pairs
VALUE_UNIT_PATTERN = re.compile(
    r'(\d+\.?\d*)\s*'
    r'(mg/dL|mg/dl|mEq/L|meq/l|g/dL|g/dl|mmol/L|mmol/l|%|U/L|u/l|IU/L|iu/l|'
    r'cells/mcL|K/uL|M/uL|fL|fl|pg|mmHg|mm\[Hg\]|kg/m2|ng/mL|ng/ml|ug/mL|'
    r'beats/min|breaths/min|/min|cm|kg|g\b|°C|°F|mmol/mol|IU/mL|ratio)',
    re.IGNORECASE
)


def _load_scispacy():
    """Try to load SciSpaCy model; return None if not available."""
    try:
        import spacy
        nlp = spacy.load(config.SCISPACY_MODEL)
        return nlp
    except Exception:
        return None


_NLP = None
_NLP_LOADED = False


def _get_nlp():
    global _NLP, _NLP_LOADED
    if not _NLP_LOADED:
        _NLP = _load_scispacy()
        _NLP_LOADED = True
    return _NLP


def extract_clinical_entities(narrative: str) -> List[Dict[str, Any]]:
    """
    Extract biomedical entities from narrative using SciSpaCy.
    Falls back to keyword-based extraction if SciSpaCy unavailable.
    """
    nlp = _get_nlp()
    if nlp is not None:
        doc = nlp(narrative)
        return [
            {
                "text": ent.text,
                "start": ent.start_char,
                "end": ent.end_char,
                "label": ent.label_,
                "source": "scispacy",
            }
            for ent in doc.ents
        ]
    else:
        return _extract_entities_regex(narrative)


def _extract_entities_regex(narrative: str) -> List[Dict[str, Any]]:
    """
    Fallback: extract lab test names via clinical alias matching.
    Used when SciSpaCy is not installed.
    """
    from .clinical_aliases import CLINICAL_ALIASES

    entities = []
    narrative_lower = narrative.lower()
    seen_spans = []

    for key, aliases in CLINICAL_ALIASES.items():
        # Try longest aliases first to avoid partial matches
        for alias in sorted(aliases, key=len, reverse=True):
            for match in re.finditer(re.escape(alias), narrative_lower):
                start, end = match.start(), match.end()
                # Avoid overlapping matches
                if any(s <= start < e or s < end <= e for s, e in seen_spans):
                    continue
                seen_spans.append((start, end))
                entities.append({
                    "text": narrative[start:end],
                    "start": start,
                    "end": end,
                    "label": "ENTITY",
                    "source": "regex_alias",
                })

    return entities


def extract_numeric_claims(narrative: str) -> List[Dict[str, Any]]:
    """
    Extract all numeric value + unit pairs from the narrative.
    Example: "creatinine was 2.8 mg/dL" → {"value": 2.8, "unit": "mg/dL", "context": "..."}
    """
    claims = []
    for match in VALUE_UNIT_PATTERN.finditer(narrative):
        value_str, unit = match.group(1), match.group(2)
        # Grab surrounding context (50 chars each side)
        start = max(0, match.start() - 50)
        end = min(len(narrative), match.end() + 50)
        context = narrative[start:end].strip()

        claims.append({
            "value": float(value_str),
            "unit": unit,
            "raw": match.group(0),
            "position": match.start(),
            "context": context,
        })

    return claims


if __name__ == "__main__":
    sample = (
        "The patient's creatinine was 2.8 mg/dL (elevated). BUN was 45 mg/dL. "
        "Hemoglobin was 11.2 g/dL, which is below the normal range. "
        "WBC count was 8.5 K/uL. Platelets 210 K/uL."
    )
    print("Entities:")
    for e in extract_clinical_entities(sample):
        print(f"  {e}")
    print("\nNumeric claims:")
    for c in extract_numeric_claims(sample):
        print(f"  {c['value']} {c['unit']}")
