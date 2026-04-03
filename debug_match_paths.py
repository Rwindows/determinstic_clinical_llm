"""
Re-runs condition validation across all 55 test cases (no LLM calls)
and reports how many condition matches went through UMLS vs Levenshtein.
Run: python debug_match_paths.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import config
from validation.entity_matcher import reset_stats, get_stats, get_levenshtein_log
from validation.validator import validate_test_case

test_files = sorted(config.TEST_CASES_DIR.glob("test_case_*.json"))
print(f"Running validation on {len(test_files)} test cases...\n")

levenshtein_cases = []  # (test_case_id, entity_text, matched_display)

reset_stats()

for tf in test_files:
    data = json.loads(tf.read_text())
    before = get_stats().copy()
    validate_test_case(data)
    after = get_stats()
    if after["levenshtein"] > before["levenshtein"]:
        levenshtein_cases.append(tf.stem)

stats = get_stats()
total = stats["umls"] + stats["levenshtein"] + stats["no_match"]

print("=" * 50)
print(f"Condition match path breakdown across 55 patients")
print("=" * 50)
print(f"  UMLS resolved   : {stats['umls']:>4}  ({100*stats['umls']/max(total,1):.1f}%)")
print(f"  Levenshtein     : {stats['levenshtein']:>4}  ({100*stats['levenshtein']/max(total,1):.1f}%)")
print(f"  No match        : {stats['no_match']:>4}  ({100*stats['no_match']/max(total,1):.1f}%)")
print(f"  Total attempts  : {total}")
print()
if levenshtein_cases:
    print(f"Test cases where Levenshtein fired ({len(levenshtein_cases)}/55):")
    for c in levenshtein_cases:
        print(f"  {c}")
else:
    print("No test cases required Levenshtein fallback.")

log = get_levenshtein_log()
if log:
    from collections import Counter
    print(f"\n{'='*70}")
    print(f"Levenshtein matches — what LLM text matched what oracle term")
    print(f"{'='*70}")
    print(f"{'LLM text':<35} {'Oracle display_clean':<35} Score")
    print(f"{'-'*70}")
    seen = Counter()
    for entry in log:
        key = (entry['llm_text'], entry['matched_display'])
        seen[key] += 1
    for (llm, oracle), count in sorted(seen.items(), key=lambda x: -x[1]):
        tag = f" (x{count})" if count > 1 else ""
        print(f"  {llm:<33} {oracle:<35} {log[[e['llm_text'] for e in log].index(llm)]['score']}{tag}")

