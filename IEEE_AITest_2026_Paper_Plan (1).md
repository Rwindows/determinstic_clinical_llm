# IEEE AITest 2026 — Paper Execution Plan

## Paper Title
**"Ontology-Grounded Validation of LLM-Generated Clinical Narratives Against Structured FHIR Source Data"**

## Conference Details
- **Conference:** 8th IEEE International Conference on Artificial Intelligence Testing (AITest 2026)
- **Tracks:** 
  - Testing & Verification of AI Systems → Verification & Validation Methodologies & Frameworks
  - Data, Policy & Observability → Data Quality Validation & Enhancement for AI
  - Domain-Specific & Physical AI → Testing AI for Critical Domain Applications
- **Format:** Short Paper (4 pages) or Full Paper (8 pages), IEEE double-column format
- **Deadline:** April 1, 2026, 23:59 AoE
- **Submission:** https://easychair.org/conferences/?conf=ieeeaitest2026
- **Review:** Double-blind (remove all author names and affiliations)
- **Template:** https://www.ieee.org/conferences/publishing/templates.html

---

## Core Thesis

When LLM inputs are structured data (typed fields, coded values, explicit constraints), the validation problem — traditionally reliant on probabilistic similarity metrics or human reviewers — becomes solvable through deterministic claim-level verification. We instantiate this approach in the clinical domain using FHIR Observations and SciSpaCy-based entity extraction, achieving fully automated, reproducible validation without human reviewers or secondary LLM judges.

**Key Differentiator from Existing Work:**
- Existing methods (BERTScore, ROUGE, cosine similarity, LLM-as-a-judge) verify LLM outputs **probabilistically** against **unstructured** source data
- Our method verifies LLM outputs **deterministically** against **structured** source data (FHIR Observations with LOINC codes, typed values, explicit reference ranges)
- This is possible because we control the input format — the structured nature of FHIR data enables exact-match verification

---

## What Already Exists (Blocks 1–5)

The existing pipeline generates clinical narratives from structured FHIR lab observations:

| Block | Function | Status |
|-------|----------|--------|
| Block 1 | **Data Ingestion** — Read FHIR Observation JSON, extract resource ID, patient ref, encounter ref, LOINC code, display name, value, unit, reference range, status, date | CHECK |
| Block 2 | **Filtering & Cleaning** — Keep status=final/amended, deduplicate by LOINC+encounter, drop null values, normalize units | CHECK |
| Block 3 | **Encounter Scoping** — Group observations by encounter ID, select single encounter, output clean list of 15–40 observations | CHECK |
| Block 4 | **Prompt Construction** — Format observations into structured prompt (test name, LOINC, value, unit, range, flag), wrap with narrative generation instruction | CHECK |
| Block 5 | **LLM Inference** — Send to GPT-4o-mini, receive narrative, store alongside original observations | CHECK |

**Action:** Verify each block in existing project. Mark as DONE, PARTIAL, or MISSING.

**Critical Requirement:** Block 5 must store BOTH the generated narrative AND the original FHIR observations together. The validation stage needs both side by side.

---

## What's New (Block 6 — The Paper Contribution)

### Block 6: Deterministic Validation Stage

**Purpose:** Automatically validate whether the LLM-generated narrative is faithful to the structured FHIR input. No human reviewers. No second LLM. Entirely programmatic and deterministic.

**Input:** Two things side by side:
1. The original cleaned FHIR Observations (what went into the LLM)
2. The LLM-generated narrative (what came out)

**Output:** A structured validation report with four metrics — fabrication rate, value accuracy, interpretation correctness, coverage — plus a line-by-line breakdown of every claim.

---

### Step 6.1 — Entity Extraction (SciSpaCy)

**What it does:** Extracts all clinical entities from the LLM-generated narrative — lab test names, conditions, clinical findings.

```python
import spacy
import scispacy

# Load biomedical NER model
nlp = spacy.load("en_core_sci_md")

def extract_clinical_entities(narrative):
    """
    Use SciSpaCy to extract clinical entities from the narrative.
    Returns list of entities with text, position, and label.
    """
    doc = nlp(narrative)
    
    clinical_entities = []
    for ent in doc.ents:
        clinical_entities.append({
            "text": ent.text,
            "start": ent.start_char,
            "end": ent.end_char,
            "label": ent.label_
        })
    
    return clinical_entities
```

**Numeric Value Extraction (Regex):**
SciSpaCy extracts entity names but doesn't cleanly separate numeric values. Use regex for value + unit pairs:

```python
import re

def extract_numeric_claims(narrative):
    """
    Extract all numeric value + unit pairs from the narrative.
    Example: "2.8 mg/dL" → (2.8, "mg/dL")
    """
    value_pattern = r'(\d+\.?\d*)\s*(mg/dL|mEq/L|g/dL|mmol/L|%|U/L|IU/L|cells/mcL|mm3|fL|pg)'
    matches = re.findall(value_pattern, narrative)
    
    return [{"value": float(v), "unit": u} for v, u in matches]
```

---

### Step 6.2 — Entity-to-Observation Matching

**What it does:** Maps each SciSpaCy-extracted entity to a FHIR Observation from the input using clinical term matching with synonym awareness.

**Note:** This uses string matching with a curated clinical alias table. No UMLS account required. If UMLS entity linking is available, it can be used as an enhanced alternative (see Future Work section).

```python
# Clinical term aliases — covers common lab test synonyms and abbreviations
CLINICAL_ALIASES = {
    "creatinine":   ["creatinine", "cr", "serum creatinine", "creat"],
    "bun":          ["bun", "blood urea nitrogen", "urea nitrogen", "urea"],
    "potassium":    ["potassium", "k+", "k", "serum potassium"],
    "sodium":       ["sodium", "na+", "na", "serum sodium"],
    "glucose":      ["glucose", "blood glucose", "fasting glucose", "blood sugar"],
    "calcium":      ["calcium", "ca", "serum calcium", "ca2+"],
    "phosphate":    ["phosphate", "phosphorus", "phos", "serum phosphate"],
    "chloride":     ["chloride", "cl", "serum chloride"],
    "bicarbonate":  ["bicarbonate", "co2", "hco3", "total co2"],
    "albumin":      ["albumin", "alb", "serum albumin"],
    "protein":      ["total protein", "protein", "serum protein"],
    "alt":          ["alt", "alanine aminotransferase", "sgpt", "alanine transaminase"],
    "ast":          ["ast", "aspartate aminotransferase", "sgot", "aspartate transaminase"],
    "alp":          ["alp", "alkaline phosphatase", "alk phos"],
    "bilirubin":    ["bilirubin", "total bilirubin", "tbili", "bili"],
    "hemoglobin":   ["hemoglobin", "hgb", "hb"],
    "hematocrit":   ["hematocrit", "hct"],
    "wbc":          ["wbc", "white blood cell", "white blood cells", "leukocytes", "white count"],
    "platelets":    ["platelets", "plt", "platelet count", "thrombocytes"],
    "rbc":          ["rbc", "red blood cell", "red blood cells", "erythrocytes", "red count"],
    "mcv":          ["mcv", "mean corpuscular volume"],
    "mch":          ["mch", "mean corpuscular hemoglobin"],
    "mchc":         ["mchc", "mean corpuscular hemoglobin concentration"],
    "rdw":          ["rdw", "red cell distribution width"],
    "mpv":          ["mpv", "mean platelet volume"],
    "gfr":          ["gfr", "glomerular filtration rate", "egfr", "estimated gfr"],
    "cholesterol":  ["cholesterol", "total cholesterol"],
    "triglycerides":["triglycerides", "trig", "tg"],
    "hdl":          ["hdl", "hdl cholesterol", "hdl-c", "high density lipoprotein"],
    "ldl":          ["ldl", "ldl cholesterol", "ldl-c", "low density lipoprotein"],
    "tsh":          ["tsh", "thyroid stimulating hormone", "thyrotropin"],
    "t4":           ["t4", "thyroxine", "free t4"],
    "t3":           ["t3", "triiodothyronine", "free t3"],
    "inr":          ["inr", "international normalized ratio"],
    "ptt":          ["ptt", "partial thromboplastin time", "aptt"],
    "pt":           ["pt", "prothrombin time"],
    "magnesium":    ["magnesium", "mg", "serum magnesium"],
    "iron":         ["iron", "serum iron", "fe"],
    "ferritin":     ["ferritin", "serum ferritin"],
    "uric_acid":    ["uric acid", "urate"],
    "crp":          ["crp", "c-reactive protein", "c reactive protein"],
    "esr":          ["esr", "sed rate", "erythrocyte sedimentation rate"],
    "hba1c":        ["hba1c", "a1c", "hemoglobin a1c", "glycated hemoglobin", "glycosylated hemoglobin"],
    "bnp":          ["bnp", "b-type natriuretic peptide", "brain natriuretic peptide", "nt-probnp"],
    "troponin":     ["troponin", "troponin i", "troponin t", "tni", "tnt"],
    "lactate":      ["lactate", "lactic acid"],
    "ammonia":      ["ammonia", "nh3"],
    "lipase":       ["lipase"],
    "amylase":      ["amylase"],
}

def match_entity_to_observation(entity_text, fhir_observations):
    """
    Match a SciSpaCy-extracted entity to a FHIR Observation
    using display name matching with clinical alias awareness.
    
    Returns the matching observation or None (potential fabrication).
    """
    entity_lower = entity_text.lower().strip()
    
    for obs in fhir_observations:
        obs_display = obs["display"].lower()
        
        # Direct match
        if entity_lower in obs_display or obs_display in entity_lower:
            return obs
        
        # Alias match
        for key, aliases in CLINICAL_ALIASES.items():
            entity_matches = any(alias in entity_lower for alias in aliases)
            obs_matches = any(alias in obs_display for alias in aliases)
            if entity_matches and obs_matches:
                return obs
    
    return None  # No match found → potential fabrication
```

**Future Enhancement (Post-Submission):**
```python
# Optional: UMLS Entity Linking (requires UMLS account + ~2GB download)
# Register at: https://uts.nlm.nih.gov/uts/signup-login
# Upgrade to UMLS linking for camera-ready version (deadline: June 1, 2026)
#
# from scispacy.linking import EntityLinker
# nlp.add_pipe("scispacy_linker", config={
#     "resolve_abbreviations": True,
#     "linker_name": "umls"
# })
```

---

### Step 6.3 — Fabrication Detection (Source Traceability Check)

**What it does:** For each clinical entity in the narrative, check if a matching observation exists in the FHIR input. No match = the LLM fabricated a clinical finding.

```python
def check_fabrications(clinical_entities, fhir_observations):
    """
    Detect fabricated entities — mentioned in narrative but NOT in input.
    
    Example: Narrative says "ALT and AST were normal" but no ALT or AST
    observations exist in the FHIR input → FABRICATION
    """
    fabrications = []
    grounded = []
    
    for entity in clinical_entities:
        if not is_lab_entity(entity["text"]):
            continue
        
        matching_obs = match_entity_to_observation(entity["text"], fhir_observations)
        
        if matching_obs:
            grounded.append({
                "entity": entity["text"],
                "matched_to": matching_obs["display"],
                "loinc": matching_obs["loinc_code"]
            })
        else:
            fabrications.append({
                "entity": entity["text"],
                "reason": f"'{entity['text']}' mentioned in narrative but NOT in input observations"
            })
    
    return grounded, fabrications

def is_lab_entity(text):
    """Check if extracted entity is a lab test name using alias table."""
    text_lower = text.lower().strip()
    for key, aliases in CLINICAL_ALIASES.items():
        if any(alias in text_lower for alias in aliases):
            return True
    return False
```

---

### Step 6.4 — Value Verification (Distortion Detection)

**What it does:** For every numeric value in the narrative, find the corresponding FHIR Observation and compare. Mismatch = value distortion.

```python
def check_values(numeric_claims, narrative_text, fhir_observations):
    """
    Verify each numeric value in the narrative against the FHIR input.
    Exact match = verified. Mismatch = distortion.
    """
    verified = []
    distortions = []
    
    for claim in numeric_claims:
        matching_obs = find_observation_for_value(
            claim["value"], claim["unit"], fhir_observations
        )
        
        if matching_obs is None:
            continue
        
        if abs(matching_obs["value"] - claim["value"]) < 0.01:
            verified.append({
                "test": matching_obs["display"],
                "value": claim["value"],
                "status": "EXACT_MATCH"
            })
        else:
            distortions.append({
                "test": matching_obs["display"],
                "input_value": matching_obs["value"],
                "narrative_value": claim["value"],
                "difference": abs(matching_obs["value"] - claim["value"])
            })
    
    return verified, distortions

def find_observation_for_value(value, unit, fhir_observations):
    """Find which observation a numeric value belongs to by unit + closest value."""
    unit_matches = [obs for obs in fhir_observations if obs["unit"] == unit]
    if len(unit_matches) == 1:
        return unit_matches[0]
    if unit_matches:
        return min(unit_matches, key=lambda obs: abs(obs["value"] - value))
    return None
```

---

### Step 6.5 — Interpretation Verification

**What it does:** When the narrative says "elevated," "low," "normal" — verify against the reference range. Pure arithmetic.

```python
def check_interpretations(narrative_text, fhir_observations):
    """
    Verify interpretation claims against reference ranges.
    is 5.8 > 5.0? → YES → "elevated" is CORRECT
    """
    interpretation_keywords = {
        "elevated": "high", "markedly elevated": "high",
        "significantly elevated": "high", "high": "high",
        "increased": "high", "above normal": "high",
        "low": "low", "decreased": "low",
        "below normal": "low", "reduced": "low", "deficient": "low",
        "normal": "normal", "within normal limits": "normal",
        "unremarkable": "normal", "wnl": "normal",
    }
    
    results = []
    
    for obs in fhir_observations:
        value = obs["value"]
        ref_low = obs["reference_range"]["low"]
        ref_high = obs["reference_range"]["high"]
        
        if value > ref_high:
            actual = "high"
        elif value < ref_low:
            actual = "low"
        else:
            actual = "normal"
        
        obs_name = obs["display"].lower()
        for keyword, normalized in interpretation_keywords.items():
            pattern1 = rf'{re.escape(obs_name)}.*?\b{re.escape(keyword)}\b'
            pattern2 = rf'\b{re.escape(keyword)}\b.*?{re.escape(obs_name)}'
            
            if re.search(pattern1, narrative_text.lower()) or re.search(pattern2, narrative_text.lower()):
                results.append({
                    "test": obs["display"],
                    "value": value,
                    "range": f"{ref_low}-{ref_high}",
                    "stated": keyword,
                    "actual": actual,
                    "correct": normalized == actual
                })
                break
    
    return results
```

---

### Step 6.6 — Coverage Check (Omission Detection)

**What it does:** Identifies which input observations the narrative skips entirely.

```python
def check_coverage(narrative_text, fhir_observations):
    """Which input observations did the narrative mention vs skip?"""
    mentioned = []
    omitted = []
    
    for obs in fhir_observations:
        obs_display = obs["display"].lower()
        obs_found = False
        
        # Check aliases
        for key, aliases in CLINICAL_ALIASES.items():
            if any(alias in obs_display for alias in aliases):
                if any(alias in narrative_text.lower() for alias in aliases):
                    obs_found = True
                    break
        
        # Check direct name
        if obs_display in narrative_text.lower():
            obs_found = True
        
        if obs_found:
            mentioned.append(obs)
        else:
            omitted.append(obs)
    
    coverage_pct = len(mentioned) / len(fhir_observations) * 100 if fhir_observations else 0
    return mentioned, omitted, coverage_pct
```

---

### Step 6.7 — Generate Validation Report

```python
import json
from datetime import datetime

def generate_validation_report(fabrications, grounded, verified_values, 
    distortions, interpretations, mentioned, omitted, coverage_pct, fhir_observations):
    """Four deterministic metrics + detailed breakdown."""
    
    total_entities = len(fabrications) + len(grounded)
    total_values = len(verified_values) + len(distortions)
    correct_interps = len([r for r in interpretations if r["correct"]])
    total_interps = len(interpretations)
    
    report = {
        "timestamp": datetime.now().isoformat(),
        "metrics": {
            "fabrication_rate": len(fabrications) / max(total_entities, 1),
            "value_accuracy": len(verified_values) / max(total_values, 1),
            "interpretation_correctness": correct_interps / max(total_interps, 1),
            "coverage": coverage_pct / 100
        },
        "summary": {
            "total_entities": total_entities,
            "grounded": len(grounded),
            "fabricated": len(fabrications),
            "values_verified": len(verified_values),
            "values_distorted": len(distortions),
            "interp_correct": correct_interps,
            "interp_incorrect": total_interps - correct_interps,
            "obs_mentioned": len(mentioned),
            "obs_omitted": len(omitted),
            "obs_total": len(fhir_observations)
        },
        "details": {
            "fabrications": fabrications,
            "distortions": distortions,
            "interpretation_errors": [r for r in interpretations if not r["correct"]],
            "omissions": [{"display": o["display"], "loinc": o["loinc_code"],
                          "value": o["value"], "unit": o["unit"]} for o in omitted]
        }
    }
    return report
```

---

## Dependencies to Install

```bash
# Core — SciSpaCy for biomedical entity extraction
pip install scispacy

# Biomedical NER model (medium — recommended)
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_core_sci_md-0.5.4.tar.gz

# Standard (likely already installed)
pip install spacy

# Optional future enhancement: UMLS entity linker
# pip install scispacy[linker]
```

---

## File Structure for Block 6

```
project/
├── blocks_1_to_5/          # Existing pipeline
│   ├── fhir_parser.py
│   ├── data_cleaner.py
│   ├── encounter_scoper.py
│   ├── prompt_builder.py
│   └── llm_inference.py
│
├── validation/             # NEW — Block 6 (paper contribution)
│   ├── entity_extractor.py # Step 6.1: SciSpaCy + regex
│   ├── entity_matcher.py   # Step 6.2: Clinical alias matching
│   ├── clinical_aliases.py # Step 6.2: Alias lookup table
│   ├── fabrication_check.py# Step 6.3: Fabrication detection
│   ├── value_check.py      # Step 6.4: Value verification
│   ├── interp_check.py     # Step 6.5: Interpretation verification
│   ├── coverage_check.py   # Step 6.6: Omission detection
│   ├── report_generator.py # Step 6.7: Validation report
│   └── validator.py        # Main orchestrator
│
├── tests/                  # 20-30 test cases
│   ├── test_case_01.json
│   └── ...
│
└── results/
    └── validation_reports/
```

---

## Paper Structure (4–8 Pages)

### Page 1: Introduction + Related Work
- LLMs generating clinical narratives from structured data — growing use case
- Validation is critical for patient safety
- Existing methods are probabilistic (BERTScore, ROUGE, cosine similarity, LLM-as-a-judge)
- **Our claim:** Structured input enables deterministic validation
- **Gap:** No method exploits structured input for deterministic LLM output validation

### Page 2: Methodology
- System Under Test: Blocks 1-5 (existing, brief description)
- Validation Framework: Block 6 architecture with diagram
- Four formal metric definitions
- Why each check is deterministic

### Page 3: Experiment + Results
- 20-30 test cases, GPT-4o-mini, synthetic FHIR data
- Aggregate metrics table
- Key findings: fabrication patterns, value vs interpretation accuracy gap, coverage analysis
- Comparison with BERTScore/ROUGE

### Page 4: Discussion + Conclusion
- Generalizability beyond clinical domain
- Limitations and future work (UMLS linking, negation handling, severity weighting)
- Conclusion: structured input solves the validation problem deterministically

---

## Five Nuances

1. **Validation is conditionally solved** — structured input is the condition
2. **Hallucination gets a formal definition** — set membership check, not subjective judgment
3. **Four independent metrics** — expose distinct failure modes invisible to aggregate scores
4. **LLMs fabricate plausible nonexistent data** — only source traceability catches it
5. **Fully automated, no expert required** — reproducible by any developer, automatable in CI/CD

---

## One-Day Timeline

| Time | Task |
|------|------|
| Hour 1 | Verify Blocks 1-5 work end-to-end |
| Hour 2 | Install SciSpaCy + model. Build entity_extractor.py and entity_matcher.py |
| Hour 3 | Build fabrication_check.py, value_check.py |
| Hour 4 | Build interp_check.py, coverage_check.py, report_generator.py, validator.py |
| Hour 5 | Run on 20-30 test cases. Collect results |
| Hour 6 | Analyze findings. Build results tables |
| Hour 7 | Write Introduction + Related Work |
| Hour 8 | Write Methodology + architecture diagram |
| Hour 9 | Write Experiment + Results |
| Hour 10 | Write Discussion + Conclusion. Format. Submit |

---

## Submission Checklist

- [ ] 4 or 8 pages in IEEE double-column format
- [ ] Author names and affiliations REMOVED (double-blind)
- [ ] Previous work cited neutrally
- [ ] Abstract (150-200 words)
- [ ] 4-6 keywords
- [ ] Architecture diagram included
- [ ] Results tables formatted
- [ ] 15-20 references
- [ ] AI usage disclosed in acknowledgments
- [ ] Submitted via EasyChair before April 1, 23:59 AoE

---

## Copilot Instructions

When handing this to GitHub Copilot to build Block 6, use this prompt:

> "Build a validation module for an LLM-generated clinical narrative pipeline. The module takes two inputs: (a) a list of FHIR Observation objects with fields loinc_code, display, value, unit, reference_range, status and (b) a string containing the LLM-generated narrative. Use SciSpaCy (en_core_sci_md model) for entity extraction and regex for numeric value extraction. Use string matching with a clinical alias table for entity-to-observation mapping — do NOT use UMLS entity linking. Do NOT use a second LLM for validation. All validation checks must be deterministic. Produce four metrics: fabrication_rate, value_accuracy, interpretation_correctness, and coverage. Return a JSON report with the four metrics and a details section listing every fabrication, value distortion, interpretation error, and omission with the source observation it was checked against."

---

## Key References

1. SciSpaCy — Neumann et al., 2019
2. FHIR Standard — HL7 FHIR R4
3. LOINC — McDonald et al.
4. UMLS — Bodenreider, 2004
5. Granular Fact-Checking — Khan et al., 2025 (arxiv, differentiation paper)
6. CREOLA Framework — Asgari et al., 2025 (Nature Digital Medicine)
7. BERTScore — Zhang et al., 2020
8. ROUGE — Lin, 2004
9. Oracle Problem — Barr et al., 2015
10. Metamorphic Testing — Chen et al., 2018
11. LLM-as-a-Judge — Zheng et al., 2023
12. LLMonFHIR — Stanford, 2024
13. Clinical Text Summarization — Van Veen et al., 2024 (Nature Medicine)
14. Clinical Terminologies — Bodenreider et al., 2018
15. Medical Hallucination Survey — 2025 medRxiv preprint
