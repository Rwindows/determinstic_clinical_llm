"""
UMLS API smoke-test using real oracle condition terms from test cases.
Run: python debug_umls.py
"""
import json
import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.DEBUG,
    format="%(levelname)s %(name)s — %(message)s",
    stream=sys.stdout,
)

sys.path.insert(0, str(Path(__file__).parent))
import config

print(f"\nUMLS_API_KEY present: {bool(config.UMLS_API_KEY)}")
print(f"Key (first 8 chars):  {config.UMLS_API_KEY[:8]}...\n")

from validation.entity_matcher import _lookup_snomed

# Collect unique (display, snomed_code) pairs from all test cases
test_dir = config.TEST_CASES_DIR
seen = {}
for f in sorted(test_dir.glob("test_case_*.json")):
    data = json.loads(f.read_text())
    for cond in data.get("oracle", {}).get("conditions", []):
        display = cond["display"]
        code = cond["snomed_code"]
        if display not in seen:
            seen[display] = code

print(f"Unique oracle condition terms across test cases: {len(seen)}\n")
print("=" * 70)
print(f"{'Oracle display':<45} {'Oracle code':<15} {'UMLS code':<15} Match?")
print("-" * 70)

match = miss = fail = 0
for display, oracle_code in sorted(seen.items()):
    umls_code = _lookup_snomed(display)
    if umls_code is None:
        status = "NO RESULT"
        fail += 1
    elif umls_code == oracle_code:
        status = "OK"
        match += 1
    else:
        status = f"MISMATCH (got {umls_code})"
        miss += 1
    print(f"  {display:<43} {oracle_code:<15} {str(umls_code):<15} {status}")

print("=" * 70)
print(f"\nSummary: {match} matched / {miss} mismatched / {fail} no result — out of {len(seen)} terms")
