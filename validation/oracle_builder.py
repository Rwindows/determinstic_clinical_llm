"""
Oracle Builder: Assembles the ground-truth triple store from FHIR resources.

Each triple is: (system, code, display, value?)
  - Observations → (LOINC, code, display, numeric_value)
  - Conditions   → (SNOMED, code, display)
  - Medications  → (RxNorm, code, display)

The oracle is built once per test case and used as the sole source of truth
for all deterministic validation checks in Block 6.
"""
import re
from typing import List, Dict, Any


def _strip_snomed_suffix(display: str) -> str:
    """Remove SNOMED semantic tag e.g. '(disorder)', '(finding)', '(situation)'."""
    return re.sub(r"\s*\([^)]+\)\s*$", "", display).strip()


def build_oracle(
    observations: List[Dict[str, Any]],
    conditions: List[Dict[str, Any]],
    medications: List[Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Build the oracle triple store from the three resource lists.

    Returns:
        {
          "observations": [{loinc_code, display, value, unit, reference_range}, ...],
          "conditions":   [{snomed_code, display, display_clean}, ...],
          "medications":  [{rxnorm_code, display}, ...],
        }
    """
    oracle_obs = [
        {
            "loinc_code": obs["loinc_code"],
            "display": obs["display"],
            "value": obs["value"],
            "unit": obs["unit"],
            "reference_range": obs.get("reference_range", {"low": None, "high": None}),
        }
        for obs in observations
    ]

    oracle_conds = [
        {
            "snomed_code": cond["snomed_code"],
            "display": cond["display"],
            "display_clean": _strip_snomed_suffix(cond["display"]),
        }
        for cond in conditions
    ]

    oracle_meds = [
        {
            "rxnorm_code": med["rxnorm_code"],
            "display": med["display"],
        }
        for med in medications
    ]

    return {
        "observations": oracle_obs,
        "conditions": oracle_conds,
        "medications": oracle_meds,
    }
