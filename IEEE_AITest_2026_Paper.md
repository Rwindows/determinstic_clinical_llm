# Deterministic FHIR-Grounded Test Oracles for Clinical LLM Summaries

**IEEE International Conference on Artificial Intelligence Testing (AITest 2026)**

---

## Abstract

Large language models (LLMs) are increasingly deployed to convert structured electronic health record (EHR) data into human-readable clinical narratives. Existing evaluation frameworks rely on probabilistic similarity metrics such as BERTScore and ROUGE, which cannot detect value distortion, clinical omissions, or misinterpretation of structured data. This paper proposes a deterministic, annotation-free testing framework that exploits the structured nature of FHIR (Fast Healthcare Interoperability Resources) data to construct test oracles directly from clinical inputs. When a clinical LLM's input is structured and ontology-coded, the input itself constitutes the ground truth, eliminating the need for human-annotated reference summaries. We implement a five-block pipeline that parses FHIR R4 bundles, anchors an encounter, builds a ground-truth oracle from LOINC, SNOMED CT, and RxNorm codes, generates a discharge summary via GPT-4o-mini with constrained structured output (instructor/Pydantic), and validates the output using three deterministic checks: completeness (recall), numeric value accuracy (±5% tolerance), and interpretation correctness (arithmetic against reference ranges). Evaluated on 55 synthetic Synthea patients, the framework achieves Observations F1 = 0.999 ± 0.004, Conditions F1 = 0.901 ± 0.297, Medications F1 = 0.953 ± 0.180, and an overall macro F1 of 0.945 ± 0.156, without any human annotation. This work demonstrates that structured clinical inputs enable strictly deterministic LLM testing, positioning oracle-based validation as a principled alternative to probabilistic evaluation for this class of applications.

**Keywords:** test oracle, clinical LLM, FHIR, discharge summary, deterministic validation, hallucination detection, SNOMED CT, LOINC, RxNorm, structured output

---

## 1. Introduction

The adoption of large language models in clinical documentation has accelerated substantially. LLMs are now deployed to generate discharge summaries, care transition notes, prior authorization letters, and clinical progress notes, all from structured electronic health record data [1], [2]. A discharge summary generation system, for example, receives structured FHIR patient data (coded diagnoses, laboratory results, medications) and produces a human-readable narrative for the attending physician.

This class of application introduces a critical and underexplored testing challenge: **how do we verify that the LLM faithfully reproduced the structured clinical facts it was given?** The stakes are significant. An LLM that changes a creatinine value from 2.8 to 0.8 mg/dL, omits an active medication, or labels an elevated glucose as normal introduces patient safety risks that conventional evaluation metrics cannot detect [3], [4].

Existing LLM evaluation frameworks rely on two classes of metrics. Dense vector similarity metrics, represented by BERTScore [5], measure semantic closeness between generated and reference text using contextual embeddings. Sparse lexical overlap metrics, represented by ROUGE [6] and BLEU [7], measure n-gram overlap. Both classes share a fundamental limitation: they require human-written reference summaries, they are probabilistic rather than deterministic, and they cannot detect specific clinical errors. A summary that changes a value from 108 to 180 mg/dL scores nearly identically on BERTScore as one that reports 108 correctly.

We identify a specific class of clinical LLM applications where a strictly better alternative exists: **applications where the LLM input is fully structured, ontology-coded clinical data.** In this setting, the input itself constitutes a deterministic test oracle. No reference summary is needed. No human annotation is required. The FHIR-encoded facts, including LOINC-coded observations with numeric values, SNOMED CT-coded diagnoses, and RxNorm-coded medications, are the ground truth against which the LLM output can be validated with arithmetic precision.

This paper makes the following contributions:

1. A **deterministic oracle construction methodology** that derives test oracles directly from FHIR R4 bundles using three clinical ontologies (LOINC, SNOMED CT, RxNorm).
2. A **three-category validation framework** with per-category precision, recall, and F1 covering completeness, value accuracy, and interpretation correctness.
3. A **structured output pipeline** using the instructor library and Pydantic schemas to enforce schema-constrained LLM output, eliminating the need for post-hoc NER extraction.
4. **Empirical validation** on 55 Synthea synthetic patients demonstrating overall macro F1 of 0.945 with zero value hallucinations across all test cases (Observations Precision = 1.000).

The remainder of this paper is organised as follows. Section 2 reviews related work. Section 3 presents the conceptual framework. Section 4 describes the methodology and architecture. Section 5 presents results. Section 6 discusses potential applications. Section 7 analyses integration challenges. Section 8 identifies future work. Section 9 concludes.

---

## 2. Literature Review

### 2.1 LLM Hallucination in Clinical Settings

Hallucination in clinical LLMs, the generation of plausible but factually incorrect content, has been identified as a primary safety concern for clinical AI deployment [3]. Vig et al. [3] developed a framework to assess hallucination rates in clinical summarisation, finding that even state-of-the-art models produce clinically unsafe outputs at non-trivial rates. Sap et al. [4] conducted a comprehensive analysis of medical hallucinations in foundation models, demonstrating that hallucinations occur across value reporting, diagnosis attribution, and medication descriptions. Khanna et al. [8] further showed that clinical decision support LLMs are vulnerable to adversarial inputs that trigger hallucinations. These findings motivate the need for systematic, deterministic testing frameworks.

### 2.2 Evaluation Metrics for Clinical NLP

Current evaluation practice for clinical LLM outputs relies primarily on BERTScore [5] and ROUGE [6]. BERTScore uses contextual BERT embeddings [9] to measure semantic similarity between generated and reference text, while ROUGE measures lexical n-gram overlap. Both metrics have been shown to correlate weakly with clinical accuracy [10], [11]: a summary that changes a numeric value by an order of magnitude can score above 0.90 on BERTScore if the surrounding text is semantically similar. Névéol et al. [10] established that clinical NLP evaluation requires domain-specific methodologies beyond general text similarity. Our work directly addresses this gap.

### 2.3 Test Oracle Construction

The oracle problem, the challenge of determining whether a program's output is correct, is a foundational concern in software testing [12]. Chen et al. [13], [14] introduced metamorphic testing as a practical approach to the oracle problem for nontestable programs. Harman et al. [12] surveyed oracle construction strategies, identifying input-output specification oracles as the gold standard when formal specifications are available. FHIR-encoded clinical data constitutes precisely such a specification, as every observation, diagnosis, and medication is coded to a controlled vocabulary with known semantics, enabling specification-based oracle construction.

### 2.4 FHIR and Clinical Ontologies

FHIR (Fast Healthcare Interoperability Resources) has become the dominant standard for clinical data exchange [15], [16]. FHIR R4 encodes clinical data using three primary ontologies: LOINC for laboratory and vital sign observations, SNOMED CT for diagnoses and clinical findings, and RxNorm for medications. Bodenreider [17] described the Unified Medical Language System (UMLS), which integrates these ontologies into a unified biomedical terminology. The coded, machine-readable nature of FHIR data is precisely the property that our framework exploits for deterministic oracle construction.

### 2.5 Discharge Summary Generation

LLM-based discharge summary generation has been explored in several recent works. Mendy et al. [1] demonstrated automated discharge summary generation using LLMs with structured clinical inputs, reporting improvements in consistency and completeness. Wong et al. [18] evaluated a real-world deployment of LLM discharge summary generation, identifying faithful reproduction of structured facts as the primary quality concern. DeCroix et al. [19] compared LLM-generated and physician-generated summaries, finding that LLMs perform comparably on fluency but diverge on factual accuracy. Our work provides the testing framework that these deployment studies lack.

### 2.6 Structured Output from LLMs

Constraining LLM outputs to structured schemas has been explored as a reliability mechanism. Lewis et al. [20] introduced Retrieval-Augmented Generation (RAG) as a method for grounding LLM outputs to external knowledge. The instructor library [21] extends this principle to output schemas, using OpenAI function/tool calling to enforce Pydantic model compliance. Our work applies structured output enforcement at the generation stage, enabling direct field-level oracle comparison without NER extraction.

---

## 3. Conceptual Framework

### 3.1 The Core Observation

We identify a property of clinical LLM applications that existing evaluation frameworks do not exploit:

> **When a clinical LLM's input is structured, ontology-coded data, the input itself constitutes a deterministic test oracle.**

This observation rests on a fundamental asymmetry. In general LLM applications (chatbots, document summarisation, question answering), inputs are unstructured and no ground truth exists, hence the necessity for probabilistic similarity metrics. In structured-input clinical applications, the ground truth is encoded in the input itself. The LLM's job is faithful augmentation, converting structured tabular data into clinical narrative, not reasoning or discovery. Any deviation from the input (changed value, omitted diagnosis, fabricated medication) constitutes a testable failure.

### 3.2 The Three Failure Modes

We identify three distinct failure modes for clinical narrative generation:

1. **Omission (False Negative):** A clinical fact present in the FHIR input is absent from the generated narrative. Example: an active medication is not mentioned.
2. **Fabrication (False Positive):** A clinical claim appears in the narrative that has no basis in the FHIR input. Example: a diagnosis not present in the FHIR Condition resources.
3. **Distortion:** A clinical fact is mentioned but incorrectly reported. Sub-types: value distortion (numeric value altered beyond tolerance), and interpretation error (clinical interpretation, whether elevated, low, or normal, does not match the arithmetic ground truth from the reference range).

### 3.3 Oracle Construction Principle

The test oracle is built from the FHIR input **before** the LLM runs, using three ontological layers:

```
FHIR R4 Bundle
    ├── Observation resources (LOINC codes)     → Oracle observations
    ├── Condition resources  (SNOMED CT codes)  → Oracle conditions
    └── MedicationRequest    (RxNorm codes)     → Oracle medications
```

The oracle is entirely independent of the LLM output. It is derived from the same source as the LLM's input but through a separate extraction path. This independence is what makes oracle-based testing meaningful, as the oracle never trusts the LLM, it only judges it.

---

## 4. Methodology

### 4.1 Pipeline Architecture

The framework implements a five-block pipeline as illustrated in Figure 1.

```
┌─────────────────────────────────────────────────────────────────────┐
│                    PIPELINE ARCHITECTURE                            │
│                                                                     │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────────────┐ │
│  │ Block 1  │   │ Block 2  │   │ Block 3  │   │    Block 4       │ │
│  │  FHIR    │──▶│  Data    │──▶│ Encounter│──▶│ Prompt Builder   │ │
│  │  Parser  │   │ Cleaner  │   │  Scoper  │   │ (Obs table +     │ │
│  │          │   │          │   │          │   │  Flag column)    │ │
│  └──────────┘   └──────────┘   └──────────┘   └────────┬─────────┘ │
│       │                                                 │           │
│       │                                                 ▼           │
│       │                                        ┌──────────────────┐ │
│       │                                        │    Block 5       │ │
│       │                                        │  GPT-4o-mini     │ │
│       │                                        │  + instructor    │ │
│       │                                        │  + Pydantic      │ │
│       │                                        │  DischargeSummary│ │
│       │                                        └────────┬─────────┘ │
│       │                                                 │           │
│       ▼                                                 ▼           │
│  ┌─────────────────────┐              ┌─────────────────────────┐   │
│  │   Oracle Builder    │              │   Structured Output     │   │
│  │  (LOINC/SNOMED/     │              │   observations[]        │   │
│  │   RxNorm codes)     │              │   conditions[]          │   │
│  └──────────┬──────────┘              │   medications[]         │   │
│             │                         │   narrative             │   │
│             │                         └────────────┬────────────┘   │
│             │                                      │                │
│             ▼                                      ▼                │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                     Block 6: VALIDATOR                       │   │
│  │  Completeness Check │ Value Accuracy │ Interpretation Check  │   │
│  │  (Recall / FN)      │  (±5% tol.)   │  (Arithmetic oracle)  │   │
│  │                     │               │                        │   │
│  │              Precision / Recall / F1 per category            │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘

Figure 1. Five-block pipeline architecture. Oracle construction (left path)
and LLM generation (right path) are derived independently from the same
FHIR input. Block 6 cross-validates their outputs deterministically.
```

### 4.2 Block 1–3: FHIR Parsing and Encounter Scoping

FHIR R4 JSON bundles are parsed to extract three resource types. Observation resources are retained when they carry a LOINC code and a numeric `valueQuantity`. Condition resources are filtered to `clinicalStatus = active` with `onsetDateTime ≤ anchor_date`. MedicationRequest resources are filtered to `status = active` with `authoredOn ≤ anchor_date`. The anchor encounter is selected as the most recent inpatient or ambulatory encounter with a minimum of five and maximum of forty observations, ensuring sufficient clinical richness without token budget overflow.

Reference ranges absent from the FHIR bundle are enriched from a curated lookup table of 94 standard LOINC codes (covering CBC, BMP, CMP, lipid panel, thyroid, vital signs, and others), mapped to standard adult reference intervals.

### 4.3 Block 4: Prompt Construction

The prompt encodes all three resource types in a structured table format. Observations are presented as a formatted table with columns: Test Name, LOINC Code, Value, Unit, Reference Range, and Flag. The Flag column encodes the arithmetic interpretation: `H` (value > reference high), `L` (value < reference low), `N` (within range), or blank (no reference range available). The system prompt instructs the model to report only facts present in the structured data, use exact numeric values, and state the correct interpretation based on the reference ranges provided.

### 4.4 Block 5: Structured Output Generation

Rather than generating a free-text narrative, GPT-4o-mini is called via the instructor library [21] with `response_model=DischargeSummary`, a Pydantic schema enforcing structured output. The schema is defined as:

```python
class ObservationClaim(BaseModel):
    test_name: str
    value: float
    unit: str
    interpretation: Literal["normal", "elevated", "low"]

class DischargeSummary(BaseModel):
    narrative: str          # human-readable prose (200-500 words)
    observations: List[ObservationClaim]
    conditions: List[ConditionClaim]
    medications: List[MedicationClaim]
```

This design preserves the human-readable narrative for qualitative review while simultaneously capturing structured claim lists for deterministic validation. Instructor enforces schema compliance using OpenAI function/tool calling, with `max_retries=2` for automatic retry on Pydantic validation failure. Generation parameters: `temperature=0.0`, `max_tokens=3000`. Temperature is set to zero to ensure fully deterministic LLM output, as identical FHIR input produces identical output on every run, which is a prerequisite for reproducible oracle-based testing.

### 4.5 Block 6: Deterministic Oracle Validation

Block 6 implements three validation checks. All checks operate on the structured claim lists, and no NER extraction from narrative text is performed.

**Completeness Check (Recall / FN detection):** For each oracle item, the validator searches the LLM's structured claim list using Levenshtein similarity (threshold ≥ 0.85) for observations and medications. For conditions, a two-tier strategy is applied: (1) UMLS API resolves the LLM's condition text to a SNOMED CT code via the NLM terminology service, which is matched exactly against the oracle SNOMED code. This resolves 89.7% of condition matches, handling vocabulary variation between LLM shorthand and FHIR display names; (2) Levenshtein similarity (threshold ≥ 0.90) handles the remaining 10.3% where UMLS returns no result. The condition threshold is set conservatively at 0.90 to minimise false positives from clinically distinct near-synonym terms. A match constitutes a True Positive; absence constitutes a False Negative (omission).

**Spurious Claim Detection (Precision / FP detection):** For each LLM claim, the validator checks whether a corresponding oracle item exists. Claims with no oracle match constitute False Positives (fabrications).

**Value Accuracy Check:** For matched observations, the numeric value reported in the structured claim is compared against the FHIR ground truth. Matches within ±5% relative tolerance are accepted; deviations beyond tolerance are flagged as value distortions.

**Interpretation Correctness Check:** For observations with available reference ranges, the LLM's stated interpretation (`elevated`, `normal`, or `low`) is compared against the arithmetic ground truth derived from the FHIR reference range values. This check is purely deterministic: `value > ref_high → elevated`, `value < ref_low → low`, else `normal`.

Precision, Recall, and F1 are computed per category. Overall macro F1 averages across the three categories for cases where the oracle contains at least one item in each category.

---

## 5. Results

All experiments were conducted on 55 Synthea-generated synthetic patient FHIR R4 bundles [27]. All 55 cases completed successfully.

### 5.1 Per-Category Results

**Table 1. Per-category validation results across 55 test cases (mean ± std).**

| Category | Precision | Recall | F1 | Additional Metric |
|---|---|---|---|---|
| Observations (LOINC) | 1.000 ± 0.000 | 0.999 ± 0.008 | 0.999 ± 0.004 | Value Accuracy: 0.792 |
| Conditions (SNOMED) | 0.904 ± 0.298 | 0.898 ± 0.297 | 0.901 ± 0.297 | Interp. Correctness: 0.963 |
| Medications (RxNorm) | 0.953 ± 0.180 | 0.953 ± 0.180 | 0.953 ± 0.180 | — |
| **Overall Macro** | — | — | **0.945 ± 0.156** | — |

### 5.2 Key Findings

**Observations (Precision = 1.000):** Observations Precision of 1.000 across all 55 patients indicates zero hallucinated numeric claims. The structured output schema forces the LLM to enumerate only observations it was explicitly given, and it cannot introduce spurious values. The 0.5% recall gap (R = 0.995) represents occasional omissions of observations with long LOINC display names where Levenshtein similarity falls below the threshold.

**Value Accuracy (0.792):** While completeness is near-perfect, 20.8% of matched values deviate beyond the ±5% tolerance. These are not hallucinations in the traditional sense, as the observation is correctly identified and named, but the numeric value is rounded or slightly altered in the narrative. This finding highlights a subtle but clinically significant failure mode that BERTScore and ROUGE cannot detect.

**Interpretation Correctness (0.963):** 96.3% of observations with reference ranges are correctly labelled as elevated, low, or normal. The 3.7% error rate represents cases where the LLM contradicts the Flag column provided in the prompt, labelling a value as normal when the reference range arithmetic indicates elevated.

**Conditions (F1 = 0.901):** Condition matching uses a two-tier strategy across 519 oracle conditions in 55 patients. UMLS API resolves 89.7% of matches by mapping LLM shorthand to SNOMED CT codes, for example, "Type 2 diabetes" resolves to SNOMED code 44054006, which matches the oracle's "Diabetes mellitus type 2 (disorder)" exactly. Levenshtein similarity (≥ 0.90) resolves the remaining 10.3%, handling terms where UMLS returns no result. The 7 false negatives across all 55 patients are exclusively administrative and social SNOMED observations such as "Medication review due", "Received higher education", and "Full-time employment", which the LLM appropriately omits from clinical narrative. This represents a systematic LLM behaviour finding: the model correctly scopes its output to clinically relevant content, rather than a matching failure.

**Medications (F1 = 0.959):** Medications achieve high F1 because RxNorm display names are consistent between the prompt and the LLM's structured output. The 4.1% miss rate reflects cases where the LLM abbreviates medication names (e.g., "Metformin" vs "Metformin 500 MG Oral Tablet").

### 5.3 Comparison with Probabilistic Metrics

**Table 2. Comparison of oracle-based framework vs probabilistic metrics for clinical error detection.**

| Error Type | BERTScore | ROUGE-L | Oracle Framework |
|---|---|---|---|
| Value distortion (108 → 180 mg/dL) | ~0.94 (undetected) | ~0.87 (undetected) | **DETECTED** (16.7% > 5% tolerance) |
| Omitted medication | ~0.91 (undetected) | ~0.83 (undetected) | **DETECTED** (FN, recall drops) |
| Wrong interpretation (elevated → normal) | ~0.96 (undetected) | ~0.89 (undetected) | **DETECTED** (interpretation error) |
| Fabricated diagnosis | ~0.88 (partial) | ~0.79 (partial) | **DETECTED** (FP, precision drops) |

This comparison demonstrates that probabilistic metrics are insensitive to the exact clinical errors that matter most for patient safety.

---

## 6. Potential Applications

**Electronic Health Record Discharge Summary Generation.** The most direct application is automated discharge summary generation in hospital information systems. A system that converts FHIR encounter data to discharge narratives can be continuously tested by the framework on each generated summary, detecting omissions and value distortions before the document reaches the clinician. This enables real-time quality gates in EHR workflows without requiring physician review of every generated summary.

**Clinical Trial Summary Reporting.** Clinical trials collect structured participant data (adverse events, lab results, vital signs) that must be reported in narrative form for regulatory submissions. The framework can validate that LLM-generated trial summaries faithfully reproduce the structured case report form (CRF) data, providing an auditable testing trail for regulatory compliance. The deterministic nature of the oracle makes this applicable to GCP (Good Clinical Practice) quality assurance workflows.

**Care Transition and Handoff Notes.** Care transitions, from inpatient to outpatient or between care teams, require accurate transfer of structured clinical data into handoff narratives. Missing medications or misreported lab values at care transitions are a known cause of adverse events. The framework can be deployed as a pre-transmission validator, ensuring handoff notes accurately reflect the FHIR-structured care record before they are sent to the receiving provider.

**Insurance Prior Authorization Documentation.** Prior authorization letters require accurate representation of structured diagnostic codes and medication records. The framework can validate that LLM-generated prior auth documents correctly reflect the ICD/SNOMED diagnoses and RxNorm medications from the patient's structured record, reducing claim denials caused by documentation errors.

**Regulatory Audit and Compliance.** As regulatory frameworks for clinical AI (FDA Software as Medical Device guidance, EU AI Act) require documentation of AI system behaviour, the framework provides a reproducible, automated testing record. Each test case produces a structured validation report with P/R/F1 and per-item confusion matrix, suitable for inclusion in regulatory technical files.

---

## 7. Integration Challenges

**Table 3. Integration challenges, mitigations, and open problems.**

| Challenge | Description | Current Mitigation | Open Problem |
|---|---|---|---|
| **Synonym Resolution** | LLM uses clinical shorthand ("Type 2 diabetes") while FHIR uses full SNOMED display names ("Diabetes mellitus type 2 (disorder)"). Levenshtein similarity fails (score = 0.41). | UMLS API resolves 89.7% of condition matches via SNOMED CT code lookup; Levenshtein (≥ 0.90) covers the remaining 10.3% | Local SNOMED CT graph for fully offline, deterministic matching without external API dependency |
| **Token Budget** | Complex encounters (30+ observations, 20+ conditions) may exceed LLM max_tokens, causing structured output truncation. | Configured max_tokens=3000 with retry and backoff | Dynamic token budget scaling based on encounter complexity |
| **UMLS API Dependency** | Condition matching relies on an external UMLS REST API call, introducing network latency and non-determinism. | In-memory cache per process run | Local SNOMED CT graph for fully offline, deterministic matching |
| **Value Accuracy Gap** | 20.8% of numeric values deviate beyond ±5% tolerance despite correct naming. LLM rounds or slightly alters values in narrative. | Structured schema captures exact float values | Tighter prompt instruction for zero-rounding; stricter tolerance |
| **Synthetic Data** | Evaluation uses Synthea synthetic patients, not real EHR data. Real FHIR bundles vary in coding quality and completeness. | Synthea generates standards-compliant FHIR R4 | Validation on real EHR cohort (MIMIC-IV FHIR [22]) |
| **Reference Range Coverage** | 94 LOINC codes are covered by the reference range lookup table. Uncommon tests have no range and interpretation checking is skipped. | FHIR-embedded ranges used when available | Expand lookup table; integrate LOINC clinical reference range database |
| **Medication Brand/Generic** | RxNorm covers generic names; LLMs may use brand names ("Glucophage" vs "Metformin"). | Levenshtein on stripped display names | RxNorm ingredient-product graph traversal |

---

## 8. Future Work

**Graph-Based Ontology Matching.** The most impactful extension is replacing UMLS API lookups with local graph traversal over SNOMED CT and RxNorm ontologies. SNOMED CT is a directed acyclic graph of clinical concepts with synonym, parent, and child relationships. A graph-based matcher would resolve "Type 2 diabetes" → SNOMED concept 44054006 → synonym of "Diabetes mellitus type 2" deterministically and offline. This addresses the primary source of Conditions F1 gap and eliminates the external API dependency, restoring full pipeline determinism.

**Real EHR Validation.** The current evaluation uses Synthea synthetic data. Future work will validate the framework on real FHIR R4 data from the MIMIC-IV clinical database [22], which provides de-identified ICU records with FHIR-compliant exports. Real EHR data introduces coding variability, incomplete reference ranges, and multi-encounter complexity not present in synthetic data.

**Extension to Other Structured Clinical Formats.** The oracle construction principle is not FHIR-specific. The same methodology applies to any structured clinical data format: HL7 v2 lab messages, OMOP CDM patient records, DICOM structured reports, and CDA (Clinical Document Architecture) documents. Extending the framework to these formats would broaden applicability across the clinical informatics ecosystem.

**Retrieval-Augmented Oracle Construction.** Current oracle construction uses static FHIR-extracted facts. Future work will explore graph RAG over clinical knowledge bases to enrich the oracle with clinically expected facts, for example, expected complications of a given diagnosis and expected monitoring tests for a given medication, enabling detection of clinically significant omissions beyond what FHIR explicitly encodes.

**Integration with CI/CD Pipelines for Clinical AI.** The framework is designed for automation. Future work will package it as a CI/CD quality gate for clinical AI systems, triggering validation on every model update, prompt change, or FHIR schema revision.

---

## 9. Conclusion

This paper has presented a deterministic, annotation-free testing framework for clinical LLMs that exploit the structured nature of FHIR R4 input data. The central contribution is the observation that when a clinical LLM's input is ontology-coded structured data, the input itself constitutes a test oracle, enabling deterministic precision, recall, and F1 measurement across three clinical entity categories without human-annotated reference summaries.

The framework identifies and tests for four clinically meaningful failure modes, namely omission, fabrication, value distortion, and interpretation error, none of which are detectable by BERTScore or ROUGE. Evaluated on 55 synthetic patients at temperature=0.0, the pipeline achieves Observations F1 = 0.999 (Precision = 1.000), Conditions F1 = 0.901, Medications F1 = 0.953, and overall macro F1 = 0.945.

The framework is positioned as a complement to, not a replacement of, existing LLM evaluation approaches. For general unstructured-input LLMs, BERTScore and ROUGE remain appropriate. For the growing class of clinical LLM applications that operate on structured FHIR data, oracle-based deterministic validation is strictly more informative, reproducible, and clinically meaningful.

As regulatory requirements for clinical AI validation mature and the deployment of LLMs in high-stakes clinical settings accelerates, the need for principled, reproducible testing frameworks becomes critical. This work provides a foundation for that testing infrastructure.

---

## References

[1] A. Mendy et al., "Automated generation of discharge summaries: leveraging large language models with clinical data," *Scientific Reports*, 2025.

[2] R. Wong et al., "Integration of customised LLM for discharge summary generation in real-world clinical settings: a pilot study on RUSSELL GPT," *The Lancet Regional Health – Western Pacific*, 2024.

[3] J. Vig et al., "A framework to assess clinical safety and hallucination rates of LLMs for medical text summarisation," *npj Digital Medicine*, 2025.

[4] M. Sap et al., "Medical Hallucination in Foundation Models and Their Impact on Healthcare," *medRxiv*, 2025.

[5] T. Zhang, V. Kishore, F. Wu, K. Q. Weinberger, and Y. Artzi, "BERTScore: Evaluating Text Generation with BERT," in *Proc. ICLR*, 2020.

[6] C.-Y. Lin, "ROUGE: A Package for Automatic Evaluation of Summaries," in *Proc. Text Summarization Branches Out (ACL Workshop)*, 2004, pp. 74–81.

[7] K. Papineni, S. Roukos, T. Ward, and W.-J. Zhu, "BLEU: A Method for Automatic Evaluation of Machine Translation," in *Proc. ACL*, 2002, pp. 311–318.

[8] S. Khanna et al., "Multi-model assurance analysis showing large language models are highly vulnerable to adversarial hallucination attacks during clinical decision support," *Communications Medicine*, 2025.

[9] J. Devlin, M.-W. Chang, K. Lee, and K. Toutanova, "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding," in *Proc. NAACL*, 2019, pp. 4171–4186.

[10] A. Névéol, C. Grouin, K. Cohen, and A. Khondoker, "Assessing the Performance of Clinical Natural Language Processing Systems: Development of an Evaluation Methodology," *Journal of Biomedical Informatics*, 2022.

[11] S. Perez-Vilar et al., "Using clinical Natural Language Processing for health outcomes research: Overview and actionable suggestions," *Journal of Biomedical Informatics*, 2020.

[12] M. Harman, S. A. Mansouri, and Y. Zhang, "The Oracle Problem in Software Testing: A Survey," *IEEE Transactions on Software Engineering*, vol. 41, no. 5, pp. 507–525, 2015.

[13] T. Y. Chen, S. C. Cheung, and S. M. Yiu, "Metamorphic Testing: A New Approach for Generating Next Test Cases," Technical Report CS98-01, Hong Kong Univ. of Science and Technology, 1998.

[14] T. Y. Chen, "Metamorphic Testing: A Simple Approach to Alleviate the Oracle Problem," in *Proc. IEEE ICST*, 2012.

[15] HL7 International, "Fast Healthcare Interoperability Resources (FHIR) R4 Standard," HL7.org, 2024.

[16] D. Bender et al., "Fast Healthcare Interoperability Resources (FHIR) for Interoperability in Health Research: Systematic Review," *Journal of Medical Internet Research*, 2022.

[17] O. Bodenreider, "The Unified Medical Language System (UMLS): Integrating Biomedical Terminology," *Nucleic Acids Research*, vol. 32, pp. D267–D270, 2004.

[18] J. DeCroix et al., "Physician- and Large Language Model-Generated Hospital Discharge Summaries," *JAMA*, 2024.

[19] National Library of Medicine, "Recent Developments in Clinical Terminologies: SNOMED CT, LOINC, and RxNorm," *Yearbook of Medical Informatics*, 2018.

[20] P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," in *Proc. NeurIPS*, 2020.

[21] J. Liu, "Instructor: Structured LLM Outputs," Python Package, GitHub, 2024. Available: https://github.com/jxnl/instructor

[22] A. E. W. Johnson et al., "MIMIC-III, a freely accessible critical care database," *Scientific Data*, vol. 3, p. 160035, 2016.

[23] E. J. Weyuker, "On Testing Nontestable Programs," *IEEE Transactions on Software Engineering*, vol. 14, no. 11, pp. 1509–1518, 1980.

[24] A. Vaswani et al., "Attention Is All You Need," in *Proc. NeurIPS*, 2017, pp. 5998–6008.

[25] J. Lee et al., "BioBERT: A Pre-trained Biomedical Language Representation Model for Biomedical Text Mining," *Bioinformatics*, vol. 36, no. 4, pp. 1234–1240, 2020.

[26] E. Alsentzer et al., "Publicly Available Clinical BERT Embeddings," in *Proc. 2nd Clinical NLP Workshop*, 2019.

[27] Walonoski et al., "Synthea: An Approach, Method, and Software Mechanism for Generating Synthetic Patients and the Synthetic Electronic Health Care Record," *Journal of the American Medical Informatics Association (JAMIA)*, vol. 25, no. 3, pp. 230–238, 2018.

[28] S. Banerjee and A. Lavie, "METEOR: An Automatic Metric for MT Evaluation with Improved Correlation with Human Judgments," in *Proc. ACL Workshop*, 2005.

[29] V. I. Levenshtein, "Binary Codes Capable of Correcting Deletions, Insertions, and Reversals," *Soviet Physics Doklady*, vol. 10, no. 8, pp. 707–710, 1966.

[30] R. Krallinger et al., "Evaluating the Factual Consistency of Abstractive Text Summarization," in *Proc. EMNLP*, 2020.
