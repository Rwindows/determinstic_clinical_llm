"""
Block 3: Patient-level Anchor Encounter Scoper

Selects the most recent encounter with sufficient lab observations as the
anchor, then collects all three resource types active as of that date:
  - observations  (from the anchor encounter)
  - conditions    (clinicalStatus=active, onset <= anchor_date)
  - medications   (status=active, authoredOn <= anchor_date)
"""
import json
from pathlib import Path
from typing import Dict, Any, Optional
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
import config
from blocks_1_to_5.fhir_parser import parse_fhir_bundle, parse_conditions_active, parse_medications_active
from blocks_1_to_5.data_cleaner import clean_observations


def select_anchor_encounter(fhir_path: str) -> Optional[Dict[str, Any]]:
    """
    For a patient FHIR bundle:
    1. Parse and clean all observations.
    2. Find the most recent encounter with >= MIN_OBS observations.
    3. Cap observations at MAX_OBS (labs first, then vitals, sorted by date).
    4. Collect conditions active as of the anchor date.
    5. Collect medications active as of the anchor date.

    Returns a dict with anchor metadata + all three resource lists,
    or None if no suitable encounter is found.
    """
    with open(fhir_path) as f:
        bundle = json.load(f)

    raw_obs = parse_fhir_bundle(fhir_path)
    cleaned = clean_observations(raw_obs)

    # Group cleaned observations by encounter reference
    enc_groups: Dict[str, list] = {}
    for obs in cleaned:
        enc = obs["encounter_ref"]
        enc_groups.setdefault(enc, []).append(obs)

    # Build candidates: encounters with enough observations
    candidates = []
    for enc, obs_list in enc_groups.items():
        if len(obs_list) >= config.MIN_OBS:
            date = max(o["date"] for o in obs_list)[:10]
            candidates.append((date, enc, obs_list))

    if not candidates:
        return None

    # Pick the most recent qualifying encounter
    candidates.sort(reverse=True)
    anchor_date, anchor_enc, enc_obs = candidates[0]

    # Cap at MAX_OBS: labs first, then vitals/other, each sorted by date
    labs = sorted(
        [o for o in enc_obs if o["category"] == "laboratory"],
        key=lambda x: x["date"],
    )
    vitals = sorted(
        [o for o in enc_obs if o["category"] != "laboratory"],
        key=lambda x: x["date"],
    )
    enc_obs = (labs + vitals)[: config.MAX_OBS]

    conditions = parse_conditions_active(bundle, anchor_date)
    medications = parse_medications_active(bundle, anchor_date)

    return {
        "anchor_encounter_ref": anchor_enc,
        "anchor_date": anchor_date,
        "observations": enc_obs,
        "conditions": conditions,
        "medications": medications,
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        result = select_anchor_encounter(sys.argv[1])
        if result:
            print("Anchor encounter :", result["anchor_encounter_ref"])
            print("Anchor date      :", result["anchor_date"])
            print("Observations     :", len(result["observations"]))
            print("Conditions       :", len(result["conditions"]))
            print("Medications      :", len(result["medications"]))
        else:
            print("No suitable encounter found")
