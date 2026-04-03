"""
Step 6.2 — Entity Matching

Three matching strategies, one per resource category:
  - Observations / Medications : Levenshtein similarity (difflib) >= threshold
                                  + clinical alias table as first-pass
  - Conditions                 : UMLS API → SNOMED CT code → exact code match
                                  + Levenshtein fallback when API key absent
"""
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Dict, List, Optional, Any

sys.path.insert(0, str(Path(__file__).parent.parent))
import config
from .clinical_aliases import CLINICAL_ALIASES, find_canonical

# In-memory UMLS lookup cache to avoid duplicate API calls
_umls_cache: Dict[str, Optional[str]] = {}

# Match path counters — reset with reset_stats(), read with get_stats()
_stats: Dict[str, int] = {"umls": 0, "levenshtein": 0, "no_match": 0}
_levenshtein_log: List[Dict[str, Any]] = []

def reset_stats() -> None:
    _stats["umls"] = 0
    _stats["levenshtein"] = 0
    _stats["no_match"] = 0
    _levenshtein_log.clear()

def get_stats() -> Dict[str, int]:
    return dict(_stats)

def get_levenshtein_log() -> List[Dict[str, Any]]:
    return list(_levenshtein_log)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _levenshtein_ratio(a: str, b: str) -> float:
    """Normalised similarity in [0, 1] using difflib SequenceMatcher."""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _strip_snomed_suffix(text: str) -> str:
    return re.sub(r"\s*\([^)]+\)\s*$", "", text).strip()


# ---------------------------------------------------------------------------
# Observation matching  (LOINC — Levenshtein + alias table)
# ---------------------------------------------------------------------------

def match_observation(
    text: str,
    oracle_obs: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """
    Match a narrative text fragment to an oracle observation.
    Strategy:
      1. Clinical alias table (fast, exact synonym lookup)
      2. Levenshtein >= LEVENSHTEIN_THRESHOLD on display name
    Returns the matching oracle observation or None.
    """
    text_lower = text.lower().strip()

    # 1. Alias table
    entity_canonical = find_canonical(text_lower)
    for obs in oracle_obs:
        obs_canonical = find_canonical(obs["display"].lower())
        if entity_canonical and obs_canonical and entity_canonical == obs_canonical:
            return obs

    # 2. Levenshtein
    best_score, best_obs = 0.0, None
    for obs in oracle_obs:
        score = _levenshtein_ratio(text_lower, obs["display"].lower())
        if score > best_score:
            best_score, best_obs = score, obs

    if best_score >= config.LEVENSHTEIN_THRESHOLD:
        return best_obs

    return None


def match_observation_by_value(
    value: float,
    unit: str,
    context: str,
    oracle_obs: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """
    Find which oracle observation a numeric value belongs to.
    Strategy: unit match + context-based name match, then closest-value fallback.
    """
    unit_lower = unit.lower().strip()

    # Try context name match + unit
    for obs in oracle_obs:
        obs_unit = obs["unit"].lower().strip()
        if not (obs_unit == unit_lower or unit_lower in obs_unit or obs_unit in unit_lower):
            continue
        canonical = find_canonical(obs["display"].lower())
        if canonical:
            for alias in CLINICAL_ALIASES.get(canonical, []):
                if alias in context.lower():
                    return obs

    # Unit-only fallback → closest value
    unit_matches = [
        obs for obs in oracle_obs
        if obs["unit"].lower() == unit_lower
        or unit_lower in obs["unit"].lower()
        or obs["unit"].lower() in unit_lower
    ]
    if not unit_matches:
        return None
    if len(unit_matches) == 1:
        return unit_matches[0]
    return min(unit_matches, key=lambda o: abs(o["value"] - value))


# ---------------------------------------------------------------------------
# Medication matching  (RxNorm — Levenshtein)
# ---------------------------------------------------------------------------

def match_medication(
    text: str,
    oracle_meds: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """
    Match a narrative drug mention to an oracle medication via Levenshtein.
    Strips dosage information before comparing.
    """
    # Remove dosage tokens like "325 MG", "Oral Tablet", etc.
    clean = re.sub(r"\b\d+(\.\d+)?\s*(mg|mcg|ml|tablet|capsule|oral|iv|sc)\b", "", text, flags=re.I).strip()
    text_lower = clean.lower()

    best_score, best_med = 0.0, None
    for med in oracle_meds:
        display_clean = re.sub(r"\b\d+(\.\d+)?\s*(mg|mcg|ml|tablet|capsule|oral|iv|sc)\b", "", med["display"], flags=re.I).strip()
        score = _levenshtein_ratio(text_lower, display_clean.lower())
        if score > best_score:
            best_score, best_med = score, med

    if best_score >= config.LEVENSHTEIN_THRESHOLD:
        return best_med

    return None


# ---------------------------------------------------------------------------
# Condition matching  (SNOMED — UMLS API + Levenshtein fallback)
# ---------------------------------------------------------------------------

def _lookup_snomed(term: str) -> Optional[str]:
    """
    Call UMLS REST API to resolve a text term to a SNOMED CT concept ID.
    Results are cached in-memory for the lifetime of the process.
    Returns SNOMED code string or None on failure / no API key.
    """
    import logging
    log = logging.getLogger(__name__)

    if not config.UMLS_API_KEY:
        log.debug("[UMLS] No API key configured — skipping lookup for %r", term)
        return None

    key = term.lower().strip()
    if key in _umls_cache:
        log.debug("[UMLS] Cache hit for %r → %s", key, _umls_cache[key])
        return _umls_cache[key]

    try:
        import requests
        log.debug("[UMLS] GET search/current for %r", key)
        resp = requests.get(
            "https://uts-ws.nlm.nih.gov/rest/search/current",
            params={
                "string": key,
                "sabs": "SNOMEDCT_US",
                "returnIdType": "code",
                "apiKey": config.UMLS_API_KEY,
            },
            timeout=5,
        )
        log.debug("[UMLS] HTTP %d for %r", resp.status_code, key)
        if resp.status_code == 200:
            results = resp.json().get("result", {}).get("results", [])
            log.debug("[UMLS] %d result(s) for %r: %s",
                      len(results), key,
                      [(r.get("ui"), r.get("name")) for r in results[:3]])
            code = results[0].get("ui") if results else None
            _umls_cache[key] = code
            log.debug("[UMLS] Resolved %r → SNOMED code %s", key, code)
            return code
        else:
            log.warning("[UMLS] Non-200 response %d for %r: %s",
                        resp.status_code, key, resp.text[:200])
    except Exception as exc:
        log.warning("[UMLS] Request failed for %r: %s", key, exc)

    _umls_cache[key] = None
    return None


def match_condition(
    text: str,
    oracle_conds: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """
    Match a narrative condition mention to an oracle condition.
    Strategy:
      1. UMLS API → SNOMED code → exact match to oracle
      2. Levenshtein on display_clean >= threshold
    """
    # 1. UMLS API
    snomed_code = _lookup_snomed(text)
    if snomed_code:
        for cond in oracle_conds:
            if cond["snomed_code"] == snomed_code:
                _stats["umls"] += 1
                return cond

    # 2. Levenshtein fallback
    text_lower = text.lower().strip()
    best_score, best_cond = 0.0, None
    for cond in oracle_conds:
        score = _levenshtein_ratio(text_lower, cond["display_clean"].lower())
        if score > best_score:
            best_score, best_cond = score, cond

    if best_score >= config.CONDITION_LEVENSHTEIN_THRESHOLD:
        _stats["levenshtein"] += 1
        _levenshtein_log.append({
            "llm_text": text,
            "matched_display": best_cond["display_clean"],
            "snomed_code": best_cond["snomed_code"],
            "score": round(best_score, 3),
        })
        return best_cond

    _stats["no_match"] += 1
    return None
