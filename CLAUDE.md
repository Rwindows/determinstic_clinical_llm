# CLAUDE.md — Project Context for Claude Code

## What this project is

A deterministic validation pipeline for clinical LLM outputs, built for an IEEE AITest 2026 paper. The core claim: LLM hallucinations in clinical narratives can be detected without an LLM judge — using only arithmetic, string matching, and medical ontology lookups.

## How to run it

```bash
# Full pipeline (inference + validation)
python run_pipeline.py

# Validation only (skip LLM calls, use existing test cases in tests/)
python run_pipeline.py --validate-only
```

Requires `.env` with `OPENAI_API_KEY` (and optionally `UMLS_API_KEY`). Copy `.env.example` as a starting point.

## Architecture in one paragraph

Blocks 1–5 (`blocks_1_to_5/`) parse a Synthea FHIR bundle, scope the encounter, clean the data, build a prompt, and call GPT-4o-mini (via `instructor`, temp=0.0) to generate a clinical narrative. Block 6 (`validation/`) then extracts entities from that narrative using SciSpaCy NER + regex, matches them against the FHIR ground-truth oracle using a clinical alias table and Levenshtein similarity (labs/meds) or the UMLS REST API → SNOMED CT code lookup (conditions), and runs deterministic checks for value accuracy, interpretation correctness, coverage (recall), and fabrication (precision).

## Key files

| File | Role |
|---|---|
| `run_pipeline.py` | Entry point — orchestrates everything |
| `config.py` | All settings loaded from `.env` |
| `blocks_1_to_5/fhir_parser.py` | Extracts LOINC observations, SNOMED conditions, RxNorm medications |
| `blocks_1_to_5/llm_inference.py` | OpenAI call + structured output |
| `validation/entity_matcher.py` | Levenshtein + UMLS API matching — the core of Block 6 |
| `validation/clinical_aliases.py` | Hardcoded synonym table (e.g. creatinine → cr, creat, serum creatinine) |
| `validation/reference_ranges.py` | Standard adult reference ranges by LOINC code — used when FHIR lacks a range |
| `validation/validator.py` | Orchestrates all Block 6 checks |
| `results/validation_reports/aggregate_results.json` | Latest benchmark results |

## Current benchmark results (55 Synthea patients)

- Observations F1: **0.9994** (precision 1.0, recall 0.9989)
- Conditions F1: **0.9008**
- Medications F1: **0.9526**
- Overall F1: **0.9452**
- Value accuracy: **79.1%** | Interpretation correctness: **96.3%**

## Matching strategy (important to understand)

- **Labs / observations**: clinical alias table first → Levenshtein ≥ 0.85 fallback
- **Medications**: Levenshtein ≥ 0.85 on drug name (after stripping dosage tokens)
- **Conditions**: UMLS REST API → SNOMED code → exact match; Levenshtein ≥ 0.97 fallback
- Thresholds are in `config.py` (`LEVENSHTEIN_THRESHOLD`, `CONDITION_LEVENSHTEIN_THRESHOLD`)

## Things to be careful about

- `.env` is gitignored — never commit real API keys. Use `.env.example` as a template.
- SciSpaCy (`en_core_sci_md`) must be installed separately via the tar.gz URL in `requirements.txt`. If missing, entity extraction falls back to regex alias matching — still works but less robust.
- UMLS API key is optional. Without it, condition matching falls back to Levenshtein only, which explains some of the conditions F1 variance.
- Reference ranges: if a FHIR bundle doesn't include them, `reference_ranges.py` fills them in from a hardcoded LOINC table. For real-world EHR data, consider extending this with a live LOINC FHIR API call.
- Data is entirely synthetic (Synthea). No real patient data.

## Paper context

IEEE AITest 2026. The paper argues that deterministic validation is preferable to LLM-as-judge for clinical AI auditing because it is reproducible, auditable, and does not introduce a second layer of LLM uncertainty. The 55-patient Synthea dataset is the evaluation corpus.
