"""
Block 1: FHIR Data Ingestion
Reads a FHIR Bundle JSON, extracts Observation resources with key fields.
"""
import json
from pathlib import Path
from typing import List, Dict, Any, Optional


def parse_fhir_bundle(fhir_path: str) -> List[Dict[str, Any]]:
    """
    Parse a FHIR Bundle JSON file and extract all Observation resources.
    Returns list of dicts with normalized fields.
    """
    with open(fhir_path, "r") as f:
        bundle = json.load(f)

    observations = []
    for entry in bundle.get("entry", []):
        resource = entry.get("resource", {})
        if resource.get("resourceType") != "Observation":
            continue

        obs = _extract_observation(resource)
        if obs:
            observations.append(obs)

    return observations


def _extract_observation(resource: Dict) -> Optional[Dict]:
    """Extract key fields from a single FHIR Observation resource."""
    # Resource ID
    resource_id = resource.get("id", "")

    # Status
    status = resource.get("status", "")

    # LOINC code + display
    loinc_code, display_name = _extract_loinc(resource)

    # Subject (patient reference)
    subject_ref = resource.get("subject", {}).get("reference", "")

    # Encounter reference
    encounter_ref = resource.get("encounter", {}).get("reference", "")

    # Effective date
    effective_date = resource.get("effectiveDateTime", resource.get("effectivePeriod", {}).get("start", ""))

    # Value (numeric)
    value, unit = _extract_value(resource)

    # Reference range
    ref_range = _extract_reference_range(resource)

    # Category
    category = _extract_category(resource)

    if loinc_code is None or value is None:
        return None

    return {
        "resource_id": resource_id,
        "patient_ref": subject_ref,
        "encounter_ref": encounter_ref,
        "loinc_code": loinc_code,
        "display": display_name,
        "value": value,
        "unit": unit,
        "reference_range": ref_range,
        "status": status,
        "date": effective_date,
        "category": category,
    }


def _extract_loinc(resource: Dict):
    """Extract LOINC code and display from Observation.code."""
    code_section = resource.get("code", {})
    for coding in code_section.get("coding", []):
        if "loinc.org" in coding.get("system", ""):
            return coding.get("code"), coding.get("display", code_section.get("text", "Unknown"))
    # fallback to text
    text = code_section.get("text", "")
    if text:
        return None, text
    return None, None


def _extract_value(resource: Dict):
    """Extract numeric value and unit."""
    vq = resource.get("valueQuantity")
    if vq:
        return vq.get("value"), vq.get("unit", "")
    # valueCodeableConcept or string — skip for now
    return None, None


def _extract_reference_range(resource: Dict):
    """Extract reference range low/high."""
    ranges = resource.get("referenceRange", [])
    if not ranges:
        return {"low": None, "high": None}
    r = ranges[0]
    low = r.get("low", {}).get("value")
    high = r.get("high", {}).get("value")
    return {"low": low, "high": high}


def _extract_category(resource: Dict):
    """Extract observation category (laboratory, vital-signs, etc.)."""
    for cat in resource.get("category", []):
        for coding in cat.get("coding", []):
            if coding.get("code"):
                return coding.get("code")
    return "unknown"


def parse_conditions_active(bundle: Dict, anchor_date: str) -> List[Dict[str, Any]]:
    """
    Extract Condition resources active as of anchor_date.
    Rules: clinicalStatus=active AND onsetDateTime <= anchor_date.
    """
    conditions = []
    for entry in bundle.get("entry", []):
        r = entry.get("resource", {})
        if r.get("resourceType") != "Condition":
            continue

        status = r.get("clinicalStatus", {}).get("coding", [{}])[0].get("code", "")
        if status != "active":
            continue

        onset = r.get("onsetDateTime", r.get("onsetPeriod", {}).get("start", ""))
        if onset and onset[:10] > anchor_date:
            continue

        coding = r.get("code", {}).get("coding", [{}])[0]
        snomed_code = coding.get("code", "")
        display = coding.get("display", r.get("code", {}).get("text", ""))

        if not snomed_code or not display:
            continue

        conditions.append({
            "resource_id": r.get("id", ""),
            "snomed_code": snomed_code,
            "display": display,
            "onset": onset[:10] if onset else "",
        })

    return conditions


def parse_medications_active(bundle: Dict, anchor_date: str) -> List[Dict[str, Any]]:
    """
    Extract MedicationRequest resources active as of anchor_date.
    Rules: status=active AND authoredOn <= anchor_date.
    Resolves medicationReference → Medication resource for RxNorm code.
    """
    by_id = {
        e["resource"]["id"]: e["resource"]
        for e in bundle.get("entry", [])
        if "id" in e.get("resource", {})
    }
    medications = []
    seen_codes = set()

    for entry in bundle.get("entry", []):
        r = entry.get("resource", {})
        if r.get("resourceType") != "MedicationRequest":
            continue

        if r.get("status") != "active":
            continue

        authored = r.get("authoredOn", "")
        if authored and authored[:10] > anchor_date:
            continue

        # Inline concept takes priority; fall back to resolving a reference
        inline = r.get("medicationCodeableConcept", {})
        if inline:
            coding = inline.get("coding", [{}])[0]
        else:
            med_ref = r.get("medicationReference", {}).get("reference", "").replace("urn:uuid:", "")
            med_res = by_id.get(med_ref, {})
            coding = med_res.get("code", {}).get("coding", [{}])[0]
        rxnorm_code = coding.get("code", "")
        display = coding.get("display", "")

        if not rxnorm_code or rxnorm_code in seen_codes:
            continue

        seen_codes.add(rxnorm_code)
        medications.append({
            "resource_id": r.get("id", ""),
            "rxnorm_code": rxnorm_code,
            "display": display,
            "authored_on": authored[:10] if authored else "",
        })

    return medications



if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        obs = parse_fhir_bundle(sys.argv[1])
        print(f"Parsed {len(obs)} observations")
        for o in obs[:3]:
            print(json.dumps(o, indent=2))
