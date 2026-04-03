"""
Block 2: Filtering & Cleaning
- Keep status=final/amended
- Keep laboratory category observations
- Deduplicate by LOINC+encounter
- Drop null values
- Normalize units
"""
from typing import List, Dict, Any


UNIT_NORMALIZATIONS = {
    "mg/dl": "mg/dL",
    "mg/DL": "mg/dL",
    "meq/l": "mEq/L",
    "g/dl": "g/dL",
    "g/DL": "g/dL",
    "mmol/l": "mmol/L",
    "u/l": "U/L",
    "iu/l": "IU/L",
    "cells/mcl": "cells/mcL",
    "10*3/ul": "cells/mcL",
    "10*6/ul": "cells/mcL",
    "{cells}/uL": "cells/mcL",
    "%": "%",
    "fl": "fL",
    "pg": "pg",
    "mm[hg]": "mmHg",
    "kg/m2": "kg/m2",
    "/min": "/min",
    "beats/min": "beats/min",
    "breaths/min": "breaths/min",
    "cel": "°C",
    "[degF]": "°F",
    "cm": "cm",
    "kg": "kg",
    "g": "g",
    "mg": "mg",
    "ng/ml": "ng/mL",
    "ug/ml": "ug/mL",
    "iu/ml": "IU/mL",
    "mmol/mol": "mmol/mol",
    "%{HbA1c}": "%",
    "{ratio}": "ratio",
    "10*3/uL": "K/uL",
    "K/uL": "K/uL",
    "M/uL": "M/uL",
    "10*6/uL": "M/uL",
}


def clean_observations(observations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Apply all cleaning steps to parsed observations."""
    # Step 1: Filter by status
    obs = [o for o in observations if o["status"] in ("final", "amended", "preliminary")]

    # Step 2: Filter by category — keep laboratory + vital-signs (both useful for narrative)
    obs = [o for o in obs if o["category"] in ("laboratory", "vital-signs", "survey")]

    # Step 3: Drop null values
    obs = [o for o in obs if o["value"] is not None and o["loinc_code"] is not None]

    # Step 4: Normalize units
    for o in obs:
        o["unit"] = UNIT_NORMALIZATIONS.get(o["unit"], o["unit"])

    # Step 5: Deduplicate by LOINC+encounter (keep first occurrence)
    seen = set()
    deduped = []
    for o in obs:
        key = (o["loinc_code"], o["encounter_ref"])
        if key not in seen:
            seen.add(key)
            deduped.append(o)

    return deduped


if __name__ == "__main__":
    import json, sys
    sys.path.insert(0, ".")
    from fhir_parser import parse_fhir_bundle
    if len(sys.argv) > 1:
        raw = parse_fhir_bundle(sys.argv[1])
        cleaned = clean_observations(raw)
        print(f"Raw: {len(raw)}, Cleaned: {len(cleaned)}")
