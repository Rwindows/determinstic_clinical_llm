"""
Step 6.7 — Validation Report Generator

Produces a structured per-category report with:
  - Precision / Recall / F1 for each category (observations, conditions, medications)
  - Confusion matrix counts: TP / Missing (FN) / Spurious (FP) / Wrong Value
  - Overall macro-averaged F1
"""
from typing import Dict, Any, List
from datetime import datetime


def generate_report(
    test_case: Dict[str, Any],
    oracle: Dict[str, Any],
    obs_result: Dict[str, Any],
    cond_result: Dict[str, Any],
    med_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Assemble the full validation report for one test case.

    Per-category structure:
        {precision, recall, f1, tp, fp (spurious), fn (missing),
         matched, missing, spurious,
         [obs only] wrong_value, value_accuracy, interpretation_correctness,
                    interpretation_errors}

    Overall: macro-averaged F1 across all three categories.
    """
    # Macro-average F1 (only include categories that have oracle items)
    f1_vals = []
    if oracle["observations"]:
        f1_vals.append(obs_result["f1"])
    if oracle["conditions"]:
        f1_vals.append(cond_result["f1"])
    if oracle["medications"]:
        f1_vals.append(med_result["f1"])

    overall_f1 = round(sum(f1_vals) / len(f1_vals), 4) if f1_vals else 0.0
    overall_p  = round((obs_result["precision"] + cond_result["precision"] + med_result["precision"]) / 3, 4)
    overall_r  = round((obs_result["recall"]    + cond_result["recall"]    + med_result["recall"])    / 3, 4)

    return {
        "test_case_id": test_case.get("test_case_id", "unknown"),
        "timestamp": datetime.now().isoformat(),
        "anchor_date": test_case.get("anchor_date", ""),
        "narrative_word_count": test_case["output"].get("word_count", 0),

        "oracle_counts": {
            "observations": len(oracle["observations"]),
            "conditions":   len(oracle["conditions"]),
            "medications":  len(oracle["medications"]),
        },

        "per_category": {
            "observations": {
                "precision":                obs_result["precision"],
                "recall":                   obs_result["recall"],
                "f1":                       obs_result["f1"],
                "tp":                       obs_result["tp"],
                "fp_spurious":              obs_result["fp"],
                "fn_missing":               obs_result["fn"],
                "value_accuracy":           obs_result["value_accuracy"],
                "interpretation_correctness": obs_result["interpretation_correctness"],
                "matched":                  obs_result["matched"],
                "missing":                  obs_result["missing"],
                "spurious":                 obs_result["spurious"],
                "wrong_value":              obs_result["wrong_value"],
                "interpretation_errors":    obs_result["interpretation_errors"],
            },
            "conditions": {
                "precision":   cond_result["precision"],
                "recall":      cond_result["recall"],
                "f1":          cond_result["f1"],
                "tp":          cond_result["tp"],
                "fp_spurious": cond_result["fp"],
                "fn_missing":  cond_result["fn"],
                "matched":     cond_result["matched"],
                "missing":     cond_result["missing"],
                "spurious":    cond_result["spurious"],
            },
            "medications": {
                "precision":   med_result["precision"],
                "recall":      med_result["recall"],
                "f1":          med_result["f1"],
                "tp":          med_result["tp"],
                "fp_spurious": med_result["fp"],
                "fn_missing":  med_result["fn"],
                "matched":     med_result["matched"],
                "missing":     med_result["missing"],
                "spurious":    med_result["spurious"],
            },
        },

        "overall": {
            "precision": overall_p,
            "recall":    overall_r,
            "f1":        overall_f1,
        },
    }
