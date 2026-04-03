"""
Block 4: Prompt Construction
Formats all three FHIR resource types into a discharge summary prompt.
"""
import re
from typing import List, Dict, Any


SYSTEM_PROMPT = """You are a clinical documentation specialist generating hospital discharge summaries.

CRITICAL REQUIREMENTS:
1. Only report facts explicitly present in the structured data below. Do NOT infer, extrapolate, or add information.
2. Use exact numeric values — do not round or alter them.
3. State the correct interpretation (elevated/low/normal) based on the reference ranges provided.
4. List every active diagnosis, every lab result, and every medication provided.
5. Write in third person ("The patient..."). Use clinical language appropriate for a physician's note.
"""

USER_PROMPT_TEMPLATE = """Generate a discharge summary for this patient based on the structured clinical data below.

ACTIVE DIAGNOSES:
{conditions_section}

LABORATORY & VITAL SIGN RESULTS (Encounter: {anchor_date}):
{observation_table}

CURRENT MEDICATIONS:
{medications_section}

The discharge summary must:
- List all active diagnoses by name
- Report every lab/vital result with its exact numeric value and whether it is normal, elevated, or low
- List all current medications by name
- Group related lab results together (e.g., metabolic panel, CBC, vitals)
- Be 200–500 words
"""


def _flag_value(value: float, ref_low, ref_high) -> str:
    if ref_low is None or ref_high is None:
        return ""
    if value > ref_high:
        return "H"
    if value < ref_low:
        return "L"
    return "N"


def _strip_snomed_suffix(display: str) -> str:
    """Remove SNOMED semantic tag, e.g. '(disorder)' or '(finding)'."""
    return re.sub(r"\s*\([^)]+\)\s*$", "", display).strip()


def build_observation_table(observations: List[Dict[str, Any]]) -> str:
    lines = [
        f"{'Test Name':<40} {'LOINC':<12} {'Value':>10} {'Unit':<12} {'Ref Range':<20} {'Flag'}",
        "-" * 105,
    ]
    for obs in observations:
        ref = obs["reference_range"]
        ref_str = ""
        if ref["low"] is not None and ref["high"] is not None:
            ref_str = f"{ref['low']}-{ref['high']}"
        elif ref["low"] is not None:
            ref_str = f">{ref['low']}"
        elif ref["high"] is not None:
            ref_str = f"<{ref['high']}"

        flag = _flag_value(obs["value"], ref["low"], ref["high"])
        lines.append(
            f"{obs['display']:<40} {obs['loinc_code']:<12} {obs['value']:>10.2f} "
            f"{obs['unit']:<12} {ref_str:<20} {flag}"
        )
    return "\n".join(lines)


def build_conditions_section(conditions: List[Dict[str, Any]]) -> str:
    if not conditions:
        return "None documented"
    lines = []
    for c in conditions:
        display = _strip_snomed_suffix(c["display"])
        lines.append(f"- {display} (SNOMED: {c['snomed_code']})")
    return "\n".join(lines)


def build_medications_section(medications: List[Dict[str, Any]]) -> str:
    if not medications:
        return "None documented"
    lines = []
    for m in medications:
        lines.append(f"- {m['display']} (RxNorm: {m['rxnorm_code']})")
    return "\n".join(lines)


def build_prompt(
    observations: List[Dict[str, Any]],
    conditions: List[Dict[str, Any]],
    medications: List[Dict[str, Any]],
    anchor_date: str = "",
) -> Dict[str, Any]:
    """
    Build the full discharge summary prompt dict.
    Enriches observations with standard reference ranges before building the table.
    Returns dict with system, user, and structured sections.
    """
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from validation.reference_ranges import enrich_reference_ranges

    observations = enrich_reference_ranges(observations)
    obs_table = build_observation_table(observations)
    cond_section = build_conditions_section(conditions)
    med_section = build_medications_section(medications)

    user_msg = USER_PROMPT_TEMPLATE.format(
        conditions_section=cond_section,
        observation_table=obs_table,
        medications_section=med_section,
        anchor_date=anchor_date,
    )

    return {
        "system": SYSTEM_PROMPT,
        "user": user_msg,
        "observation_table": obs_table,
        "observations": observations,
        "conditions": conditions,
        "medications": medications,
    }
