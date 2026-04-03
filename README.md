# Deterministic Clinical LLM Validation Pipeline

A deterministic, code-based validation framework for clinical narrative generation using LLMs. Built for the IEEE AITest 2026 paper on hallucination detection in clinical AI.

## What It Does

The pipeline takes a patient's FHIR bundle, asks an LLM (GPT-4o-mini) to generate a clinical narrative, then deterministically validates that narrative against the ground-truth FHIR data — no LLM judge, no embeddings, pure arithmetic and string matching.

**Key result (55 Synthea patients):**
- Observations F1: **0.9994** (precision 1.0, recall 0.9989)
- Conditions F1: **0.9008**
- Medications F1: **0.9526**
- Overall F1: **0.9452**
- Value accuracy: **79.1%** | Interpretation correctness: **96.3%**

---

## Pipeline Architecture

```
FHIR Bundle (patient JSON)
        │
        ▼
Block 1 — FHIR Parser          Extract observations (LOINC), conditions (SNOMED), medications (RxNorm)
Block 2 — Encounter Scoper     Select the most clinically relevant encounter window
Block 3 — Data Cleaner         Normalize units, deduplicate, filter by obs count thresholds
Block 4 — Prompt Builder       Build structured prompt with FHIR data
Block 5 — LLM Inference        GPT-4o-mini generates clinical narrative (temp=0.0)
        │
        ▼
Block 6 — Deterministic Validation
    6.1  Entity Extraction      SciSpaCy NER + regex for numeric value/unit pairs
    6.2  Entity Matching        Alias table → Levenshtein (labs/meds) | UMLS API → SNOMED (conditions)
    6.3  Oracle Builder         Assembles FHIR ground-truth triple store
    6.4  Value Verification     Numeric value comparison within 5% tolerance
    6.5  Interpretation Check   "elevated/low/normal" vs arithmetic from reference range
    6.6  Coverage Check         Recall — did the narrative mention all FHIR entities?
    6.7  Fabrication Check      Precision — did the narrative invent entities not in FHIR?
        │
        ▼
Validation Report (JSON per patient + aggregate_results.json)
```

---

## Setup

### 1. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# SciSpaCy biomedical NER model (install separately)
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_core_sci_md-0.5.4.tar.gz
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your API keys
```

Required keys in `.env`:
```
OPENAI_API_KEY=sk-...
UMLS_API_KEY=...        # optional — enables SNOMED matching via UMLS REST API
```

### 3. Run the pipeline

```bash
# Full pipeline: inference + validation (all 55 patients)
python run_pipeline.py

# Validation only (skip LLM inference, use existing test cases)
python run_pipeline.py --validate-only
```

Results are written to `results/validation_reports/`.

---

## Project Structure

```
.
├── blocks_1_to_5/          # LLM inference pipeline
│   ├── fhir_parser.py      # Extract LOINC/SNOMED/RxNorm from FHIR bundle
│   ├── encounter_scoper.py # Select relevant encounter window
│   ├── data_cleaner.py     # Normalize and filter observations
│   ├── prompt_builder.py   # Build LLM prompt from structured FHIR data
│   └── llm_inference.py    # OpenAI call + structured output (instructor)
│
├── validation/             # Deterministic validation (Block 6)
│   ├── entity_extractor.py # SciSpaCy NER + regex numeric extraction
│   ├── entity_matcher.py   # Levenshtein + UMLS API matching
│   ├── clinical_aliases.py # Synonym table (creatinine → cr, creat, ...)
│   ├── oracle_builder.py   # Build ground-truth triple store from FHIR
│   ├── reference_ranges.py # Standard adult reference ranges by LOINC code
│   ├── value_check.py      # Numeric value distortion detection
│   ├── interp_check.py     # Qualitative interpretation verification
│   ├── report_generator.py # Per-patient JSON report
│   └── validator.py        # Orchestrates all Block 6 checks
│
├── synthetic/output/fhir/  # 55 Synthea patient FHIR bundles (input)
├── tests/                  # Generated test cases (FHIR + narrative pairs)
├── results/                # Validation reports
│   └── validation_reports/
│       ├── aggregate_results.json
│       └── report_test_case_*.json
│
├── run_pipeline.py         # Main entry point
├── config.py               # Loads all settings from .env
├── requirements.txt
└── .env.example
```

---

## Key Design Decisions

- **No LLM judge** — all validation is arithmetic or string-based, making it fully reproducible and auditable
- **UMLS API for conditions only** — conditions are matched via SNOMED CT code (UMLS REST API), with Levenshtein as fallback when no API key is set
- **Reference ranges fallback** — if the FHIR bundle lacks a reference range, `reference_ranges.py` fills it in from a hardcoded LOINC table (standard adult ranges)
- **SciSpaCy optional** — if not installed, entity extraction falls back to the clinical alias regex table
- **Temperature = 0.0** — LLM inference is run deterministically

---

## Data

Synthetic patient data generated with [Synthea](https://github.com/synthetichealth/synthea) — 55 patients, Massachusetts population, FHIR R4 format. No real patient data is used anywhere in this project.
