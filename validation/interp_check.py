"""
Step 6.5 — Interpretation Verification
Checks whether qualitative claims ("elevated", "low", "normal") in the narrative
are arithmetically correct given the reference range in the FHIR data.
Purely deterministic: value > ref_high → "elevated" is correct.
"""
import re
from typing import List, Dict, Any


# Map of narrative keywords → normalized interpretation
INTERPRETATION_KEYWORDS = {
    "markedly elevated": "high",
    "significantly elevated": "high",
    "severely elevated": "high",
    "mildly elevated": "high",
    "slightly elevated": "high",
    "above normal": "high",
    "above the normal": "high",
    "above reference": "high",
    "elevated": "high",
    "increased": "high",
    "high": "high",
    "above": "high",
    "exceeded": "high",
    "exceeds": "high",

    "below normal": "low",
    "below the normal": "low",
    "below reference": "low",
    "below the reference": "low",
    "markedly low": "low",
    "significantly low": "low",
    "mildly low": "low",
    "slightly low": "low",
    "decreased": "low",
    "reduced": "low",
    "deficient": "low",
    "low": "low",
    "below": "low",

    "within normal limits": "normal",
    "within normal range": "normal",
    "within the normal": "normal",
    "within normal": "normal",
    "unremarkable": "normal",
    "normal limits": "normal",
    "normal range": "normal",
    "wnl": "normal",
    "normal": "normal",
}

# Sort by length descending so longer phrases match first
_SORTED_KEYWORDS = sorted(INTERPRETATION_KEYWORDS.keys(), key=len, reverse=True)


def _actual_interpretation(value: float, ref_low, ref_high) -> str:
    """Arithmetic ground truth: high / low / normal. Returns 'unknown' if no range."""
    if ref_low is None or ref_high is None:
        return "unknown"
    if value > ref_high:
        return "high"
    if value < ref_low:
        return "low"
    return "normal"


def _find_keyword_near_obs(obs_name: str, narrative_lower: str, window: int = 150) -> str:
    """
    Search for interpretation keywords near the observation name in the narrative.
    Returns the matched keyword or '' if none found.
    """
    obs_lower = obs_name.lower()
    # Find all positions of the obs name (or any alias)
    positions = []
    for match in re.finditer(re.escape(obs_lower), narrative_lower):
        positions.append(match.start())

    if not positions:
        # Try aliases
        from .clinical_aliases import CLINICAL_ALIASES, find_canonical
        canonical = find_canonical(obs_lower)
        if canonical:
            for alias in CLINICAL_ALIASES.get(canonical, []):
                for match in re.finditer(re.escape(alias), narrative_lower):
                    positions.append(match.start())

    if not positions:
        return ""

    for pos in positions:
        excerpt = narrative_lower[max(0, pos - window): pos + len(obs_lower) + window]
        for keyword in _SORTED_KEYWORDS:
            if keyword in excerpt:
                return keyword

    return ""


def check_interpretations(
    narrative_text: str,
    fhir_observations: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    For each FHIR observation with a reference range:
    1. Compute the ground-truth interpretation (high/low/normal) from arithmetic
    2. Find what the narrative says about it
    3. Compare → correct or incorrect

    Returns list of dicts with full details for every checked interpretation.
    """
    narrative_lower = narrative_text.lower()
    results = []

    for obs in fhir_observations:
        ref = obs.get("reference_range", {})
        ref_low = ref.get("low")
        ref_high = ref.get("high")

        # Skip observations without reference range — can't verify
        if ref_low is None or ref_high is None:
            continue

        value = obs["value"]
        actual = _actual_interpretation(value, ref_low, ref_high)

        if actual == "unknown":
            continue

        keyword = _find_keyword_near_obs(obs["display"], narrative_lower)
        if not keyword:
            continue  # No interpretation stated — skip (covered by omission check)

        stated_normalized = INTERPRETATION_KEYWORDS.get(keyword, "unknown")
        correct = stated_normalized == actual

        results.append({
            "test": obs["display"],
            "loinc": obs["loinc_code"],
            "value": value,
            "ref_range": f"{ref_low}–{ref_high}",
            "actual_interpretation": actual,
            "stated_keyword": keyword,
            "stated_normalized": stated_normalized,
            "correct": correct,
        })

    return results
