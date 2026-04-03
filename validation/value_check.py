"""
Step 6.4 — Value Verification (Distortion Detection)
Compares each numeric value in the narrative against the FHIR input.
Exact match (within tolerance) = verified. Otherwise = distortion.
"""
from typing import List, Dict, Any, Tuple
from .entity_matcher import match_value_to_observation


TOLERANCE = 0.05  # 5% relative tolerance for floating point comparison


def check_values(
    numeric_claims: List[Dict[str, Any]],
    fhir_observations: List[Dict[str, Any]],
) -> Tuple[List[Dict], List[Dict]]:
    """
    For each numeric value extracted from the narrative:
    - Find its source FHIR observation
    - Compare the value
    - Exact match → verified; mismatch → distortion

    Returns (verified, distortions)
    """
    verified = []
    distortions = []
    unmatched = []

    for claim in numeric_claims:
        v = claim["value"]
        u = claim["unit"]
        ctx = claim.get("context", "")

        matching_obs = match_value_to_observation(v, u, fhir_observations, context=ctx)

        if matching_obs is None:
            unmatched.append(claim)
            continue

        source_val = matching_obs["value"]
        diff = abs(source_val - v)
        rel_diff = diff / max(abs(source_val), 1e-9)

        if diff < 0.01 or rel_diff < TOLERANCE:
            verified.append({
                "test": matching_obs["display"],
                "loinc": matching_obs["loinc_code"],
                "narrative_value": v,
                "source_value": source_val,
                "unit": u,
                "status": "EXACT_MATCH" if diff < 0.01 else "WITHIN_TOLERANCE",
            })
        else:
            distortions.append({
                "test": matching_obs["display"],
                "loinc": matching_obs["loinc_code"],
                "source_value": source_val,
                "narrative_value": v,
                "unit": u,
                "absolute_diff": round(diff, 4),
                "relative_diff_pct": round(rel_diff * 100, 2),
            })

    return verified, distortions
