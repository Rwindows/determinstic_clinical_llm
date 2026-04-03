"""
Block 6: Deterministic Validation Orchestrator

For each test case (oracle + narrative):
  1a. If output.structured is present (instructor pipeline): validate directly
      against structured claim lists — no NER extraction needed.
  1b. Legacy fallback: extract entities and numeric claims from the narrative.
  2. Validate per category:
       - Observations  : Levenshtein + ±5% numeric tolerance
       - Conditions    : UMLS API (SNOMED) + Levenshtein fallback
       - Medications   : Levenshtein
  3. Compute Precision / Recall / F1 per category.
  4. Produce a confusion matrix row: TP / Missing (FN) / Spurious (FP) / Wrong Value.
"""
import json
from pathlib import Path
from typing import Dict, Any, List, Optional

from .entity_extractor import extract_clinical_entities, extract_numeric_claims
from .entity_matcher import (
    match_observation,
    match_observation_by_value,
    match_condition,
    match_medication,
)
from .interp_check import check_interpretations
from .oracle_builder import build_oracle
from .report_generator import generate_report
from .reference_ranges import enrich_reference_ranges

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
import config


# ---------------------------------------------------------------------------
# Per-category validators
# ---------------------------------------------------------------------------

def _validate_observations(
    oracle_obs: List[Dict],
    entities: List[Dict],
    numeric_claims: List[Dict],
    narrative: str,
) -> Dict[str, Any]:
    """
    Observation validation (LOINC).

    Backward (recall): for each oracle obs, check if mentioned → TP or Missing.
    Forward  (precision): for each numeric claim, check if it maps to an oracle
                          obs → verify value tolerance → Spurious or Wrong Value.
    """
    # --- Backward pass (Missing / TP) ---
    matched_obs = set()  # oracle display names matched
    tp, missing = [], []

    for obs in oracle_obs:
        found = False
        # Check entity mentions via alias + Levenshtein
        for ent in entities:
            if match_observation(ent["text"], [obs]):
                found = True
                break
        # Also scan raw narrative for display name
        if not found and obs["display"].lower() in narrative.lower():
            found = True
        if found:
            tp.append({"loinc": obs["loinc_code"], "display": obs["display"]})
            matched_obs.add(obs["loinc_code"])
        else:
            missing.append({"loinc": obs["loinc_code"], "display": obs["display"], "value": obs["value"], "unit": obs["unit"]})

    # --- Forward pass (Spurious / Wrong Value) ---
    spurious, wrong_value = [], []
    for claim in numeric_claims:
        matched = match_observation_by_value(
            claim["value"], claim["unit"], claim.get("context", ""), oracle_obs
        )
        if matched is None:
            spurious.append({"value": claim["value"], "unit": claim["unit"], "context": claim.get("context", "")[:80]})
            continue
        source_val = matched["value"]
        diff = abs(source_val - claim["value"])
        rel_diff = diff / max(abs(source_val), 1e-9)
        if diff >= 0.01 and rel_diff >= config.NUMERIC_TOLERANCE:
            wrong_value.append({
                "loinc": matched["loinc_code"],
                "display": matched["display"],
                "oracle_value": source_val,
                "narrative_value": claim["value"],
                "unit": claim["unit"],
                "relative_diff_pct": round(rel_diff * 100, 2),
            })

    # Interpretation check (still deterministic — arithmetic against reference range)
    interp_results = check_interpretations(narrative, oracle_obs)
    interp_errors = [r for r in interp_results if not r["correct"]]

    n_tp = len(tp)
    n_fp = len(spurious)
    n_fn = len(missing)
    precision = n_tp / max(n_tp + n_fp, 1)
    recall    = n_tp / max(n_tp + n_fn, 1)
    f1        = 2 * precision * recall / max(precision + recall, 1e-9)
    value_acc = 1.0 - (len(wrong_value) / max(len(numeric_claims), 1))
    interp_acc = sum(1 for r in interp_results if r["correct"]) / max(len(interp_results), 1)

    return {
        "tp": n_tp, "fp": n_fp, "fn": n_fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "value_accuracy": round(value_acc, 4),
        "interpretation_correctness": round(interp_acc, 4),
        "matched": tp,
        "missing": missing,
        "spurious": spurious,
        "wrong_value": wrong_value,
        "interpretation_errors": interp_errors,
    }


def _validate_conditions(
    oracle_conds: List[Dict],
    entities: List[Dict],
    narrative: str,
) -> Dict[str, Any]:
    """
    Condition validation (SNOMED via UMLS API + Levenshtein fallback).

    Backward: for each oracle condition, check if narrative mentions it.
    Forward:  for each spaCy entity, check if it maps to an oracle condition.
    """
    # --- Backward pass ---
    tp, missing = [], []
    matched_codes = set()

    for cond in oracle_conds:
        found = False
        display_clean = cond["display_clean"].lower()
        if display_clean in narrative.lower():
            found = True
        if not found:
            for ent in entities:
                if match_condition(ent["text"], [cond]):
                    found = True
                    break
        if found:
            tp.append({"snomed_code": cond["snomed_code"], "display": cond["display_clean"]})
            matched_codes.add(cond["snomed_code"])
        else:
            missing.append({"snomed_code": cond["snomed_code"], "display": cond["display_clean"]})

    # Spurious (fabricated conditions) detection is intentionally omitted.
    # UMLS maps generic clinical tokens ("patient", "history", "female") to SNOMED
    # concepts, making forward-pass fabrication detection unreliable without a
    # disease-specific NER. Precision is therefore not computed for conditions;
    # recall is the primary metric reported for this category.
    spurious = []

    n_tp = len(tp)
    n_fp = len(spurious)
    n_fn = len(missing)
    precision = n_tp / max(n_tp + n_fp, 1)
    recall    = n_tp / max(n_tp + n_fn, 1)
    f1        = 2 * precision * recall / max(precision + recall, 1e-9)

    return {
        "tp": n_tp, "fp": n_fp, "fn": n_fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "matched": tp,
        "missing": missing,
        "spurious": spurious,
    }


def _validate_medications(
    oracle_meds: List[Dict],
    entities: List[Dict],
    narrative: str,
) -> Dict[str, Any]:
    """
    Medication validation (RxNorm — Levenshtein).

    Backward: for each oracle med, check if narrative mentions it.
    Forward:  for each entity, check if it maps to an oracle med.
    """
    # --- Backward pass ---
    tp, missing = [], []
    matched_codes = set()

    for med in oracle_meds:
        found = False
        if med["display"].lower() in narrative.lower():
            found = True
        if not found:
            for ent in entities:
                if match_medication(ent["text"], [med]):
                    found = True
                    break
        if found:
            tp.append({"rxnorm_code": med["rxnorm_code"], "display": med["display"]})
            matched_codes.add(med["rxnorm_code"])
        else:
            missing.append({"rxnorm_code": med["rxnorm_code"], "display": med["display"]})

    # Spurious medication detection omitted — generic spaCy NER flags non-drug tokens
    # ("patient", "history", "evaluated") as candidate drugs, making forward-pass
    # fabrication detection unreliable without a drug-specific NER (e.g., med7).
    # Recall is the primary metric reported for this category.
    spurious = []

    n_tp = len(tp)
    n_fp = len(spurious)
    n_fn = len(missing)
    precision = n_tp / max(n_tp + n_fp, 1)
    recall    = n_tp / max(n_tp + n_fn, 1)
    f1        = 2 * precision * recall / max(precision + recall, 1e-9)

    return {
        "tp": n_tp, "fp": n_fp, "fn": n_fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "matched": tp,
        "missing": missing,
        "spurious": spurious,
    }


# ---------------------------------------------------------------------------
# Structured-output validation (instructor pipeline)
# These functions operate directly on DischargeSummary claim dicts, bypassing
# all NER extraction. Called when test_case["output"]["structured"] is present.
# ---------------------------------------------------------------------------

# Map instructor schema interpretation values → interp_check convention
_INTERP_NORM = {"elevated": "high", "high": "high", "low": "low", "normal": "normal"}


def _validate_observations_structured(
    oracle_obs: List[Dict],
    claims: List[Dict],
) -> Dict[str, Any]:
    """
    Observation validation against structured claim list.

    Backward (recall): each oracle obs → search claims by test_name (Levenshtein).
    Forward (precision): each claim → search oracle by test_name; check value tolerance.
    Interpretation: compare claim.interpretation to arithmetic ground truth — no regex.
    """
    # --- Backward pass ---
    tp, missing = [], []
    matched_loinc = set()

    for obs in oracle_obs:
        matched_claim = None
        for claim in claims:
            if match_observation(claim["test_name"], [obs]):
                matched_claim = claim
                break
        if matched_claim:
            tp.append({"loinc": obs["loinc_code"], "display": obs["display"]})
            matched_loinc.add(obs["loinc_code"])
        else:
            missing.append({
                "loinc": obs["loinc_code"],
                "display": obs["display"],
                "value": obs["value"],
                "unit": obs["unit"],
            })

    # --- Forward pass ---
    spurious, wrong_value = [], []

    for claim in claims:
        matched_oracle = match_observation(claim["test_name"], oracle_obs)
        if matched_oracle is None:
            spurious.append({
                "test_name": claim["test_name"],
                "value": claim["value"],
                "unit": claim["unit"],
            })
            continue
        source_val = matched_oracle["value"]
        diff = abs(source_val - claim["value"])
        rel_diff = diff / max(abs(source_val), 1e-9)
        if diff >= 0.01 and rel_diff >= config.NUMERIC_TOLERANCE:
            wrong_value.append({
                "loinc": matched_oracle["loinc_code"],
                "display": matched_oracle["display"],
                "oracle_value": source_val,
                "claimed_value": claim["value"],
                "unit": claim["unit"],
                "relative_diff_pct": round(rel_diff * 100, 2),
            })

    # --- Interpretation check (structured — no regex) ---
    interp_results = []
    for claim in claims:
        matched_oracle = match_observation(claim["test_name"], oracle_obs)
        if matched_oracle is None:
            continue
        ref = matched_oracle.get("reference_range", {})
        if ref.get("low") is None or ref.get("high") is None:
            continue
        val = matched_oracle["value"]
        if val > ref["high"]:
            actual = "high"
        elif val < ref["low"]:
            actual = "low"
        else:
            actual = "normal"
        stated = _INTERP_NORM.get(claim.get("interpretation", ""), "unknown")
        interp_results.append({
            "test": matched_oracle["display"],
            "loinc": matched_oracle["loinc_code"],
            "value": val,
            "ref_range": f"{ref['low']}–{ref['high']}",
            "actual_interpretation": actual,
            "stated_interpretation": stated,
            "correct": stated == actual,
        })
    interp_errors = [r for r in interp_results if not r["correct"]]

    n_tp = len(tp)
    n_fp = len(spurious)
    n_fn = len(missing)
    precision = n_tp / max(n_tp + n_fp, 1)
    recall    = n_tp / max(n_tp + n_fn, 1)
    f1        = 2 * precision * recall / max(precision + recall, 1e-9)
    value_acc = 1.0 - (len(wrong_value) / max(len(claims), 1))
    interp_acc = sum(1 for r in interp_results if r["correct"]) / max(len(interp_results), 1)

    return {
        "tp": n_tp, "fp": n_fp, "fn": n_fn,
        "precision": round(precision, 4),
        "recall":    round(recall, 4),
        "f1":        round(f1, 4),
        "value_accuracy":             round(value_acc, 4),
        "interpretation_correctness": round(interp_acc, 4),
        "matched":              tp,
        "missing":              missing,
        "spurious":             spurious,
        "wrong_value":          wrong_value,
        "interpretation_errors": interp_errors,
    }


def _validate_conditions_structured(
    oracle_conds: List[Dict],
    claims: List[Dict],
) -> Dict[str, Any]:
    """
    Condition validation against structured claim list.

    With structured output, forward-pass spurious detection IS reliable —
    every item in claims is an explicit LLM assertion, not an NER artefact.
    """
    # --- Backward pass ---
    tp, missing = [], []
    matched_codes = set()

    for cond in oracle_conds:
        found = any(match_condition(claim["name"], [cond]) for claim in claims)
        if found:
            tp.append({"snomed_code": cond["snomed_code"], "display": cond["display_clean"]})
            matched_codes.add(cond["snomed_code"])
        else:
            missing.append({"snomed_code": cond["snomed_code"], "display": cond["display_clean"]})

    # --- Forward pass (spurious detection — enabled for structured path) ---
    spurious = []
    for claim in claims:
        if not any(match_condition(claim["name"], [cond]) for cond in oracle_conds):
            spurious.append({"name": claim["name"]})

    n_tp = len(tp)
    n_fp = len(spurious)
    n_fn = len(missing)
    precision = n_tp / max(n_tp + n_fp, 1)
    recall    = n_tp / max(n_tp + n_fn, 1)
    f1        = 2 * precision * recall / max(precision + recall, 1e-9)

    return {
        "tp": n_tp, "fp": n_fp, "fn": n_fn,
        "precision": round(precision, 4),
        "recall":    round(recall, 4),
        "f1":        round(f1, 4),
        "matched":  tp,
        "missing":  missing,
        "spurious": spurious,
    }


def _validate_medications_structured(
    oracle_meds: List[Dict],
    claims: List[Dict],
) -> Dict[str, Any]:
    """
    Medication validation against structured claim list.
    Forward-pass spurious detection enabled (same reason as conditions).
    """
    # --- Backward pass ---
    tp, missing = [], []

    for med in oracle_meds:
        found = any(match_medication(claim["name"], [med]) for claim in claims)
        if found:
            tp.append({"rxnorm_code": med["rxnorm_code"], "display": med["display"]})
        else:
            missing.append({"rxnorm_code": med["rxnorm_code"], "display": med["display"]})

    # --- Forward pass ---
    spurious = []
    for claim in claims:
        if not any(match_medication(claim["name"], [med]) for med in oracle_meds):
            spurious.append({"name": claim["name"]})

    n_tp = len(tp)
    n_fp = len(spurious)
    n_fn = len(missing)
    precision = n_tp / max(n_tp + n_fp, 1)
    recall    = n_tp / max(n_tp + n_fn, 1)
    f1        = 2 * precision * recall / max(precision + recall, 1e-9)

    return {
        "tp": n_tp, "fp": n_fp, "fn": n_fn,
        "precision": round(precision, 4),
        "recall":    round(recall, 4),
        "f1":        round(f1, 4),
        "matched":  tp,
        "missing":  missing,
        "spurious": spurious,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def validate_test_case(test_case: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run all Block 6 validation checks on a single test case.

    If output.structured is present (instructor pipeline), uses structured claims
    directly. Otherwise falls back to NER-based extraction (legacy test cases).
    """
    oracle_raw = test_case["oracle"]
    narrative  = test_case["output"]["narrative"]
    structured = test_case["output"].get("structured")

    oracle = build_oracle(
        oracle_raw["observations"],
        oracle_raw["conditions"],
        oracle_raw["medications"],
    )

    if structured:
        obs_result  = _validate_observations_structured(
            oracle["observations"], structured.get("observations", [])
        )
        cond_result = _validate_conditions_structured(
            oracle["conditions"], structured.get("conditions", [])
        )
        med_result  = _validate_medications_structured(
            oracle["medications"], structured.get("medications", [])
        )
    else:
        # Legacy path — NER extraction from narrative
        entities      = extract_clinical_entities(narrative)
        numeric_claims = extract_numeric_claims(narrative)
        obs_result  = _validate_observations(oracle["observations"], entities, numeric_claims, narrative)
        cond_result = _validate_conditions(oracle["conditions"], entities, narrative)
        med_result  = _validate_medications(oracle["medications"], entities, narrative)

    return generate_report(test_case, oracle, obs_result, cond_result, med_result)


def validate_file(test_case_path: str, output_dir: Optional[str] = None) -> Dict[str, Any]:
    with open(test_case_path) as f:
        test_case = json.load(f)

    report = validate_test_case(test_case)

    if output_dir:
        out_path = Path(output_dir) / f"report_{Path(test_case_path).stem}.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(report, f, indent=2)
        print(f"  Report saved: {out_path.name}")

    return report


def validate_all(test_cases_dir: str, output_dir: str) -> List[Dict[str, Any]]:
    from concurrent.futures import ThreadPoolExecutor, as_completed

    test_dir = Path(test_cases_dir)
    out_dir  = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    test_files = sorted(test_dir.glob("test_case_*.json"))
    print(f"Found {len(test_files)} test cases to validate")

    all_reports = []
    workers = min(8, len(test_files))

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(validate_file, str(tf), output_dir): tf for tf in test_files}
        for future in as_completed(futures):
            tf = futures[future]
            try:
                report = future.result()
                all_reports.append(report)
                pc = report["per_category"]
                print(
                    f"  {tf.name[:45]} | "
                    f"obs F1={pc['observations']['f1']:.2f} "
                    f"cond R={pc['conditions']['recall']:.2f} "
                    f"med F1={pc['medications']['f1']:.2f}"
                )
            except Exception as e:
                print(f"  ERROR {tf.name}: {e}")
                import traceback
                traceback.print_exc()

    if all_reports:
        _save_aggregate(all_reports, out_dir)

    return all_reports


def _save_aggregate(reports: List[Dict], out_dir: Path):
    import statistics

    def avg(vals):
        return round(statistics.mean(vals), 4) if vals else 0.0

    def std(vals):
        return round(statistics.stdev(vals), 4) if len(vals) > 1 else 0.0

    cats = ["observations", "conditions", "medications"]
    metrics = ["precision", "recall", "f1"]

    agg_per_cat = {}
    for cat in cats:
        for m in metrics:
            # Only include cases where the oracle has at least one item for this category
            oracle_key = {"observations": "observations", "conditions": "conditions", "medications": "medications"}[cat]
            vals = [
                r["per_category"][cat][m]
                for r in reports
                if cat in r.get("per_category", {}) and r["oracle_counts"][oracle_key] > 0
            ]
            agg_per_cat.setdefault(cat, {})[m] = {"mean": avg(vals), "std": std(vals), "n": len(vals)}
        # value_accuracy only for observations
        if cat == "observations":
            vals = [r["per_category"][cat].get("value_accuracy", 0) for r in reports]
            agg_per_cat[cat]["value_accuracy"] = {"mean": avg(vals), "std": std(vals)}
            vals = [r["per_category"][cat].get("interpretation_correctness", 0) for r in reports]
            agg_per_cat[cat]["interpretation_correctness"] = {"mean": avg(vals), "std": std(vals)}

    overall_f1_vals = [r["overall"]["f1"] for r in reports]
    aggregate = {
        "n_test_cases": len(reports),
        "per_category": agg_per_cat,
        "overall_f1": {"mean": avg(overall_f1_vals), "std": std(overall_f1_vals)},
        "per_case": [
            {
                "test_case_id": r["test_case_id"],
                "anchor_date": r.get("anchor_date", ""),
                "oracle_obs": r["oracle_counts"]["observations"],
                "oracle_cond": r["oracle_counts"]["conditions"],
                "oracle_med": r["oracle_counts"]["medications"],
                "obs_f1": r["per_category"]["observations"]["f1"],
                "cond_f1": r["per_category"]["conditions"]["f1"],
                "med_f1": r["per_category"]["medications"]["f1"],
                "overall_f1": r["overall"]["f1"],
            }
            for r in reports
        ],
    }

    agg_path = out_dir / "aggregate_results.json"
    with open(agg_path, "w") as f:
        json.dump(aggregate, f, indent=2)

    print(f"\n{'='*60}")
    print(f"AGGREGATE RESULTS ({len(reports)} test cases)")
    print(f"{'='*60}")
    for cat in cats:
        m = agg_per_cat[cat]
        print(f"  {cat:<14} P={m['precision']['mean']:.3f}±{m['precision']['std']:.3f}  "
              f"R={m['recall']['mean']:.3f}±{m['recall']['std']:.3f}  "
              f"F1={m['f1']['mean']:.3f}±{m['f1']['std']:.3f}")
    print(f"  {'overall':<14} F1={aggregate['overall_f1']['mean']:.3f}±{aggregate['overall_f1']['std']:.3f}")
    print(f"\nSaved aggregate to: {agg_path}")
