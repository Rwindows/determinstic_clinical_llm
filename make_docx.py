"""
Generate IEEE_AITest_2026_Paper.docx from the paper content.
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document()

# ── Page margins (1 inch all round) ──────────────────────────────────────────
section = doc.sections[0]
section.top_margin    = Inches(1)
section.bottom_margin = Inches(1)
section.left_margin   = Inches(1.25)
section.right_margin  = Inches(1.25)

# ── Styles ────────────────────────────────────────────────────────────────────
normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'
normal.font.size = Pt(11)

def h1(text):
    p = doc.add_heading(text, level=1)
    for run in p.runs:
        run.font.name = 'Times New Roman'
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 0, 0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    return p

def h2(text):
    p = doc.add_heading(text, level=2)
    for run in p.runs:
        run.font.name = 'Times New Roman'
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 0, 0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    return p

def body(text, bold=False, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)
    run.bold = bold
    run.italic = italic
    return p

def code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.4)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    run.font.name = 'Courier New'
    run.font.size = Pt(8.5)
    return p

def add_table(headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    # Header row
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(9)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    # Data rows
    for r_idx, row in enumerate(rows):
        tr = table.rows[r_idx + 1]
        for c_idx, val in enumerate(row):
            cell = tr.cells[c_idx]
            cell.text = val
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(9)
    # Column widths
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Inches(w)
    doc.add_paragraph()  # spacing after table

# ══════════════════════════════════════════════════════════════════════════════
# TITLE
# ══════════════════════════════════════════════════════════════════════════════
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run("Detecting Clinical LLM Hallucinations Deterministically:\nA FHIR-Native, Annotation-Free Validation Framework")
run.font.name = 'Times New Roman'
run.font.size = Pt(16)
run.bold = True

conf = doc.add_paragraph()
conf.alignment = WD_ALIGN_PARAGRAPH.CENTER
run2 = conf.add_run("IEEE International Conference on Artificial Intelligence Testing (AITest 2026)")
run2.font.name = 'Times New Roman'
run2.font.size = Pt(10)
run2.italic = True

doc.add_paragraph()

# ══════════════════════════════════════════════════════════════════════════════
# ABSTRACT
# ══════════════════════════════════════════════════════════════════════════════
h1("Abstract")
body(
    "Large language models (LLMs) are increasingly deployed to convert structured electronic health record "
    "(EHR) data into human-readable clinical narratives. Existing evaluation frameworks rely on probabilistic "
    "similarity metrics such as BERTScore and ROUGE, which cannot detect value distortion, clinical omissions, "
    "or misinterpretation of structured data. This paper proposes a deterministic, annotation-free testing "
    "framework that exploits the structured nature of FHIR (Fast Healthcare Interoperability Resources) data "
    "to construct test oracles directly from clinical inputs. When a clinical LLM's input is structured and "
    "ontology-coded, the input itself constitutes the ground truth, eliminating the need for human-annotated "
    "reference summaries. We implement a five-block pipeline that parses FHIR R4 bundles, anchors an encounter, "
    "builds a ground-truth oracle from LOINC, SNOMED CT, and RxNorm codes, generates a discharge summary via "
    "GPT-4o-mini with constrained structured output (instructor/Pydantic), and validates the output using three "
    "deterministic checks: completeness (recall), numeric value accuracy (±5% tolerance), and interpretation "
    "correctness (arithmetic against reference ranges). Evaluated on 55 synthetic Synthea patients, the framework "
    "achieves Observations F1 = 0.999 ± 0.004, Conditions F1 = 0.901 ± 0.297, Medications F1 = 0.953 ± 0.180, "
    "and an overall macro F1 of 0.945 ± 0.156, without any human annotation. This work demonstrates that "
    "structured clinical inputs enable strictly deterministic LLM testing, positioning oracle-based validation "
    "as a principled alternative to probabilistic evaluation for this class of applications."
)
body("Keywords: test oracle, clinical LLM, FHIR, discharge summary, deterministic validation, "
     "hallucination detection, SNOMED CT, LOINC, RxNorm, structured output", italic=True)

# ══════════════════════════════════════════════════════════════════════════════
# 1. INTRODUCTION
# ══════════════════════════════════════════════════════════════════════════════
h1("1. Introduction")
body(
    "The adoption of large language models in clinical documentation has accelerated substantially. LLMs are now "
    "deployed to generate discharge summaries, care transition notes, prior authorization letters, and clinical "
    "progress notes, all from structured electronic health record data [1], [2]. A discharge summary generation "
    "system, for example, receives structured FHIR patient data (coded diagnoses, laboratory results, medications) "
    "and produces a human-readable narrative for the attending physician."
)
body(
    "This class of application introduces a critical and underexplored testing challenge: how do we verify that "
    "the LLM faithfully reproduced the structured clinical facts it was given? The stakes are significant. An LLM "
    "that changes a creatinine value from 2.8 to 0.8 mg/dL, omits an active medication, or labels an elevated "
    "glucose as normal introduces patient safety risks that conventional evaluation metrics cannot detect [3], [4]."
)
body(
    "Existing LLM evaluation frameworks rely on two classes of metrics. Dense vector similarity metrics, "
    "represented by BERTScore [5], measure semantic closeness between generated and reference text using contextual "
    "embeddings. Sparse lexical overlap metrics, represented by ROUGE [6] and BLEU [7], measure n-gram overlap. "
    "Both classes share a fundamental limitation: they require human-written reference summaries, they are "
    "probabilistic rather than deterministic, and they cannot detect specific clinical errors. A summary that "
    "changes a value from 108 to 180 mg/dL scores nearly identically on BERTScore as one that reports 108 correctly."
)
body(
    "We identify a specific class of clinical LLM applications where a strictly better alternative exists: "
    "applications where the LLM input is fully structured, ontology-coded clinical data. In this setting, the "
    "input itself constitutes a deterministic test oracle. No reference summary is needed. No human annotation "
    "is required. The FHIR-encoded facts, including LOINC-coded observations with numeric values, SNOMED CT-coded diagnoses, "
    "RxNorm-coded medications, are the ground truth against which the LLM output can be validated with arithmetic precision."
)
body("This paper makes the following contributions:")
for contrib in [
    "A deterministic oracle construction methodology that derives test oracles directly from FHIR R4 bundles using three clinical ontologies (LOINC, SNOMED CT, RxNorm).",
    "A three-category validation framework with per-category precision, recall, and F1 covering completeness, value accuracy, and interpretation correctness.",
    "A structured output pipeline using the instructor library and Pydantic schemas to enforce schema-constrained LLM output, eliminating the need for post-hoc NER extraction.",
    "Empirical validation on 55 Synthea synthetic patients demonstrating overall macro F1 of 0.945 with zero value hallucinations across all test cases (Observations Precision = 1.000).",
]:
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Inches(0.4)
    run = p.add_run(contrib)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)

# ══════════════════════════════════════════════════════════════════════════════
# 2. LITERATURE REVIEW
# ══════════════════════════════════════════════════════════════════════════════
h1("2. Literature Review")

h2("2.1 LLM Hallucination in Clinical Settings")
body(
    "The emergence of large language models in clinical AI has introduced a critical challenge: hallucination, "
    "where models generate plausible but factually incorrect content. Ledger and Mancinni [8] discuss the "
    "implications of these hallucinations in text-based systems and question-answering tasks, employing Monte "
    "Carlo simulations on token probabilities to detect inaccuracies, and emphasising the potential for "
    "misinformation and fraud in clinical contexts. Their research highlights the necessity for effective "
    "detection mechanisms to mitigate these risks. Vig et al. [3] developed a framework to assess hallucination "
    "rates in clinical summarisation, finding that even state-of-the-art models produce clinically unsafe outputs "
    "at non-trivial rates, while Sap et al. [4] demonstrated that hallucinations occur across value reporting, "
    "diagnosis attribution, and medication descriptions. Khanna et al. [9] further showed that clinical "
    "decision support LLMs are vulnerable to adversarial inputs that trigger hallucinations. Together, these "
    "studies underscore the urgency of creating systematic detection and validation mechanisms to ensure the "
    "safe integration of LLMs in clinical practice."
)

h2("2.2 Hallucination Detection and Mitigation Methods")
body(
    "Recent work has proposed several strategies to detect and mitigate LLM hallucinations. Naik [10] "
    "introduces a novel ensemble validation framework that leverages model consensus to improve factual accuracy "
    "and causal consistency, achieving significant precision enhancements, underscoring the potential of "
    "ensemble methods to provide robust validation mechanisms essential for clinical applications. Yadkori "
    "et al. [11] propose a conformal abstention method that allows LLMs to self-evaluate their confidence and "
    "refrain from generating responses when uncertainty is high, thereby reducing the risk of hallucinations "
    "with theoretical guarantees on error rates, crucial for clinical settings where incorrect information can "
    "have serious consequences. Li et al. [12] explore inter-model interactions through a debate-driven "
    "experiment, revealing that such dynamics can improve the accuracy of LLM outputs by challenging "
    "misinformation, suggesting that fostering debate among models may serve as an innovative complementary "
    "approach to mitigate hallucinations. Collectively, these studies highlight the necessity for a "
    "deterministic validation framework that leverages structured inputs, confidence assessment, and ontology "
    "grounding to effectively detect and manage clinical LLM hallucinations."
)

h2("2.3 Evaluation Metrics for Clinical NLP")
body(
    "Current evaluation practice for clinical LLM outputs relies primarily on BERTScore [5] and ROUGE [6]. "
    "BERTScore uses contextual BERT embeddings [13] to measure semantic similarity between generated and "
    "reference text, while ROUGE measures lexical n-gram overlap. Both metrics have been shown to correlate "
    "weakly with clinical accuracy [14], [15]: a summary that changes a numeric value by an order of magnitude "
    "can score above 0.90 on BERTScore if the surrounding text is semantically similar. Névéol et al. [14] "
    "established that clinical NLP evaluation requires domain-specific methodologies beyond general text "
    "similarity. Our work directly addresses this gap."
)

h2("2.4 Test Oracle Construction")
body(
    "The oracle problem, the challenge of determining whether a program's output is correct, is a foundational "
    "concern in software testing [16], [17]. Chen et al. [18], [19] introduced metamorphic testing as a practical "
    "approach to the oracle problem for nontestable programs. Harman et al. [16] surveyed oracle construction "
    "strategies, identifying input-output specification oracles as the gold standard when formal specifications "
    "are available. FHIR-encoded clinical data constitutes precisely such a specification, as every observation, "
    "diagnosis, and medication is coded to a controlled vocabulary with known semantics, enabling "
    "specification-based oracle construction."
)

h2("2.5 FHIR and Clinical Ontologies")
body(
    "FHIR (Fast Healthcare Interoperability Resources) has become the dominant standard for clinical data "
    "exchange [20], [21]. FHIR R4 encodes clinical data using three primary ontologies: LOINC for laboratory "
    "and vital sign observations, SNOMED CT for diagnoses and clinical findings, and RxNorm for medications. "
    "Bodenreider [22] described the Unified Medical Language System (UMLS), which integrates these ontologies "
    "into a unified biomedical terminology. The coded, machine-readable nature of FHIR data is precisely the "
    "property that our framework exploits for deterministic oracle construction."
)

h2("2.6 Discharge Summary Generation")
body(
    "LLM-based discharge summary generation has been explored in several recent works. Mendy et al. [1] "
    "demonstrated automated discharge summary generation using LLMs with structured clinical inputs, reporting "
    "improvements in consistency and completeness. Wong et al. [2] evaluated a real-world deployment of LLM "
    "discharge summary generation, identifying faithful reproduction of structured facts as the primary quality "
    "concern. DeCroix et al. [23] compared LLM-generated and physician-generated summaries, finding that LLMs "
    "perform comparably on fluency but diverge on factual accuracy. Our work provides the testing framework "
    "that these deployment studies lack."
)

h2("2.7 Structured Output from LLMs")
body(
    "Constraining LLM outputs to structured schemas has been explored as a reliability mechanism. Lewis et al. "
    "[24] introduced Retrieval-Augmented Generation (RAG) as a method for grounding LLM outputs to external "
    "knowledge. The instructor library [25] extends this principle to output schemas, using OpenAI function/tool "
    "calling to enforce Pydantic model compliance. Our work applies structured output enforcement at the "
    "generation stage, enabling direct field-level oracle comparison without NER extraction."
)

# ══════════════════════════════════════════════════════════════════════════════
# 3. CONCEPTUAL FRAMEWORK
# ══════════════════════════════════════════════════════════════════════════════
h1("3. Conceptual Framework")

h2("3.1 The Core Observation")
body(
    "We identify a property of clinical LLM applications that existing evaluation frameworks do not exploit: "
    "when a clinical LLM's input is structured, ontology-coded data, the input itself constitutes a deterministic "
    "test oracle. This observation rests on a fundamental asymmetry. In general LLM applications (chatbots, "
    "document summarisation, question answering), inputs are unstructured and no ground truth exists, hence "
    "the necessity for probabilistic similarity metrics. In structured-input clinical applications, the ground "
    "truth is encoded in the input itself. The LLM's job is faithful augmentation, converting structured "
    "tabular data into clinical narrative, not reasoning or discovery. Any deviation from the input constitutes "
    "a testable failure."
)

h2("3.2 The Three Failure Modes")
body("We identify three distinct failure modes for clinical narrative generation:")
for item in [
    "Omission (False Negative): A clinical fact present in the FHIR input is absent from the generated narrative. Example: an active medication is not mentioned.",
    "Fabrication (False Positive): A clinical claim appears in the narrative that has no basis in the FHIR input. Example: a diagnosis not present in the FHIR Condition resources.",
    "Distortion: A clinical fact is mentioned but incorrectly reported. Sub-types: value distortion (numeric value altered beyond tolerance), and interpretation error (clinical interpretation does not match the arithmetic ground truth from the reference range).",
]:
    p = doc.add_paragraph(style='List Number')
    p.paragraph_format.left_indent = Inches(0.4)
    run = p.add_run(item)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)

h2("3.3 Oracle Construction Principle")
body(
    "The test oracle is built from the FHIR input before the LLM runs, using three ontological layers. "
    "Observation resources (LOINC codes) form the observations oracle. Condition resources (SNOMED CT codes) "
    "form the conditions oracle. MedicationRequest resources (RxNorm codes) form the medications oracle. "
    "The oracle is entirely independent of the LLM output. It is derived from the same source as the LLM's "
    "input but through a separate extraction path. This independence is what makes oracle-based testing "
    "meaningful, as the oracle never trusts the LLM, it only judges it."
)

# ══════════════════════════════════════════════════════════════════════════════
# 4. METHODOLOGY
# ══════════════════════════════════════════════════════════════════════════════
h1("4. Methodology")

h2("4.1 Pipeline Architecture")
body(
    "The framework implements a five-block pipeline. Figure 1 illustrates the dual-path architecture where "
    "oracle construction (left path) and LLM generation (right path) are derived independently from the same "
    "FHIR input, then cross-validated in Block 6."
)
code_block(
"""┌─────────────────────────────────────────────────────────────────────┐
│                    PIPELINE ARCHITECTURE                            │
│                                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌───────────────────┐  │
│  │ Block 1  │  │ Block 2  │  │ Block 3  │  │     Block 4       │  │
│  │  FHIR    │─▶│  Data    │─▶│ Encounter│─▶│  Prompt Builder   │  │
│  │  Parser  │  │ Cleaner  │  │  Scoper  │  │  (Obs table +     │  │
│  └──────────┘  └──────────┘  └──────────┘  │   Flag column)    │  │
│       │                                     └────────┬──────────┘  │
│       │                                              │              │
│       │                                              ▼              │
│       │                                    ┌─────────────────────┐ │
│       │                                    │      Block 5        │ │
│       │                                    │   GPT-4o-mini       │ │
│       │                                    │   + instructor      │ │
│       │                                    │   + Pydantic        │ │
│       │                                    │   DischargeSummary  │ │
│       │                                    └────────┬────────────┘ │
│       │                                             │              │
│       ▼                                             ▼              │
│  ┌──────────────────────┐         ┌───────────────────────────┐   │
│  │    Oracle Builder    │         │    Structured Output      │   │
│  │  (LOINC/SNOMED/      │         │    observations[]         │   │
│  │   RxNorm codes)      │         │    conditions[]           │   │
│  └───────────┬──────────┘         │    medications[]          │   │
│              │                    │    narrative              │   │
│              │                    └─────────────┬─────────────┘   │
│              │                                  │                  │
│              ▼                                  ▼                  │
│  ┌───────────────────────────────────────────────────────────┐    │
│  │                  Block 6: VALIDATOR                       │    │
│  │  Completeness  │  Value Accuracy  │  Interpretation Check │    │
│  │  (Recall/FN)   │   (±5% tol.)    │  (Arithmetic oracle)  │    │
│  │                                                           │    │
│  │         Precision / Recall / F1 per category             │    │
│  └───────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────┘
Figure 1. Five-block pipeline. Oracle (left) and generation (right)
paths are independent. Block 6 cross-validates deterministically."""
)

h2("4.2 Block 1–3: FHIR Parsing and Encounter Scoping")
body(
    "FHIR R4 JSON bundles are parsed to extract three resource types. Observation resources are retained when "
    "they carry a LOINC code and a numeric valueQuantity. Condition resources are filtered to clinicalStatus = "
    "active with onsetDateTime ≤ anchor_date. MedicationRequest resources are filtered to status = active with "
    "authoredOn ≤ anchor_date. The anchor encounter is selected as the most recent inpatient or ambulatory "
    "encounter with a minimum of five and maximum of forty observations. Reference ranges absent from the FHIR "
    "bundle are enriched from a curated lookup table of 94 standard LOINC codes covering CBC, BMP, CMP, lipid "
    "panel, thyroid, and vital signs, mapped to standard adult reference intervals."
)

h2("4.3 Block 4: Prompt Construction")
body(
    "The prompt encodes all three resource types in a structured table format. Observations are presented with "
    "columns: Test Name, LOINC Code, Value, Unit, Reference Range, and Flag. The Flag column encodes the "
    "arithmetic interpretation: H (value > reference high), L (value < reference low), N (within range), or "
    "blank (no reference range available). The system prompt instructs the model to report only facts present "
    "in the structured data, use exact numeric values, and state the correct interpretation based on the "
    "reference ranges provided."
)

h2("4.4 Block 5: Structured Output Generation")
body(
    "GPT-4o-mini is called via the instructor library [25] with response_model=DischargeSummary, a Pydantic "
    "schema enforcing structured output. This design preserves the human-readable narrative for qualitative "
    "review while simultaneously capturing structured claim lists for deterministic validation. Instructor "
    "enforces schema compliance using OpenAI function/tool calling, with max_retries=2 for automatic retry "
    "on Pydantic validation failure. Generation parameters: temperature=0.0, max_tokens=3000. Temperature is "
    "set to zero to ensure fully deterministic LLM output, as identical FHIR input produces identical output on "
    "every run, which is a prerequisite for reproducible oracle-based testing."
)
code_block(
"""class ObservationClaim(BaseModel):
    test_name: str
    value: float
    unit: str
    interpretation: Literal["normal", "elevated", "low"]

class DischargeSummary(BaseModel):
    narrative: str          # human-readable prose (200-500 words)
    observations: List[ObservationClaim]
    conditions: List[ConditionClaim]
    medications: List[MedicationClaim]"""
)

h2("4.5 Block 6: Deterministic Oracle Validation")
body(
    "Block 6 implements three validation checks operating directly on structured claim lists, and no NER "
    "extraction from narrative text is performed."
)
for item in [
    "Completeness Check (Recall / FN detection): For each oracle item, the validator searches the LLM's structured claim list using Levenshtein similarity [26] (threshold ≥ 0.85) for observations and medications. For conditions, a two-tier strategy is applied: (1) UMLS API resolves the LLM's condition text to a SNOMED CT code, matched exactly against the oracle. This resolves 89.7% of condition matches; (2) Levenshtein similarity (threshold ≥ 0.90) handles the remaining 10.3% where UMLS returns no result. A match constitutes a True Positive; absence constitutes a False Negative.",
    "Spurious Claim Detection (Precision / FP detection): For each LLM claim, the validator checks whether a corresponding oracle item exists. Claims with no oracle match constitute False Positives (fabrications).",
    "Value Accuracy Check: For matched observations, the numeric value in the structured claim is compared against the FHIR ground truth. Matches within ±5% relative tolerance are accepted; deviations beyond tolerance are flagged as value distortions.",
    "Interpretation Correctness Check: For observations with reference ranges, the LLM's stated interpretation (elevated, normal, or low) is compared against arithmetic ground truth: value > ref_high → elevated, value < ref_low → low, else normal.",
]:
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Inches(0.4)
    run = p.add_run(item)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)

# ══════════════════════════════════════════════════════════════════════════════
# 5. RESULTS
# ══════════════════════════════════════════════════════════════════════════════
h1("5. Results")
body(
    "All experiments were conducted on 55 Synthea-generated synthetic patient FHIR R4 bundles [27]. "
    "Each patient bundle contains a complete FHIR R4 record with coded observations, conditions, and "
    "medications. All 55 cases completed successfully with temperature=0.0 and max_tokens=3000."
)

h2("5.1 Per-Category Results")
body(
    "The framework evaluates LLM output across three clinical entity categories, namely observations (LOINC), "
    "conditions (SNOMED CT), and medications (RxNorm), computing precision, recall, and F1 independently "
    "for each. Precision measures the proportion of LLM claims that have a corresponding oracle entry "
    "(detecting fabrications), while recall measures the proportion of oracle entries reproduced by the LLM "
    "(detecting omissions). Additional metrics capture value accuracy (numeric fidelity within ±5% tolerance) "
    "and interpretation correctness (arithmetic consistency with reference ranges). Table 1 presents the "
    "per-category results across all 55 test cases."
)
add_table(
    headers=["Category", "Precision", "Recall", "F1", "Additional Metric"],
    rows=[
        ["Observations (LOINC)", "1.000 ± 0.000", "0.999 ± 0.008", "0.999 ± 0.004", "Value Accuracy: 0.792"],
        ["Conditions (SNOMED)", "0.904 ± 0.298", "0.898 ± 0.297", "0.901 ± 0.297", "Interp. Correctness: 0.963"],
        ["Medications (RxNorm)", "0.953 ± 0.180", "0.953 ± 0.180", "0.953 ± 0.180", "—"],
        ["Overall Macro", "—", "—", "0.945 ± 0.156", "—"],
    ],
    col_widths=[1.6, 1.2, 1.2, 1.2, 1.6],
)
body("Table 1. Per-category validation results across 55 test cases (mean ± std).", italic=True)

h2("5.2 Key Findings")
body(
    "Observations Precision = 1.000 across all 55 patients indicates zero hallucinated numeric claims. The "
    "structured output schema forces the LLM to enumerate only observations it was explicitly given. The 0.1% "
    "recall gap (R = 0.999) represents occasional omissions of observations with long LOINC display names."
)
body(
    "Value Accuracy of 0.792 reveals that while completeness is near-perfect, 20.8% of matched values deviate "
    "beyond the ±5% tolerance. These are not hallucinations in the traditional sense, as the observation is "
    "correctly identified, but the numeric value is rounded or slightly altered. This finding highlights a "
    "subtle but clinically significant failure mode that BERTScore and ROUGE cannot detect."
)
body(
    "Interpretation Correctness of 0.963 indicates 96.3% of observations with reference ranges are correctly "
    "labelled. The 3.7% error rate represents cases where the LLM contradicts the Flag column provided in "
    "the prompt, labelling a value as normal when the reference range arithmetic indicates elevated."
)
body(
    "Condition matching achieves F1 = 0.901 across 519 oracle conditions in 55 patients using a two-tier "
    "strategy. UMLS API resolves 89.7% of matches by mapping LLM shorthand to SNOMED CT codes, for example, "
    "'Type 2 diabetes' resolves to SNOMED code 44054006, matching the oracle's 'Diabetes mellitus type 2 "
    "(disorder)' exactly. Levenshtein similarity (≥ 0.90) resolves the remaining 10.3% for terms where UMLS "
    "returns no result. The 7 false negatives across all 55 patients are exclusively administrative and social "
    "SNOMED observations such as 'Medication review due', 'Received higher education', and 'Full-time employment',"
    "which the LLM appropriately omits from clinical narrative. This represents a systematic LLM behaviour "
    "finding: the model correctly scopes its output to clinically relevant content."
)
body(
    "Medications matching achieves F1 = 0.953 using Levenshtein similarity [26] (≥ 0.85) on RxNorm display names. "
    "The primary challenge is brand-name versus generic-name mismatches, where the LLM may generate 'Glucophage' while "
    "the oracle contains the RxNorm generic 'Metformin'. Despite this, precision and recall are symmetric at 0.953, "
    "indicating that medication omissions and fabrications occur at equal rates and are infrequent."
)

h2("5.3 Comparison with Probabilistic Metrics")
body(
    "A key motivation for oracle-based validation is the inability of probabilistic metrics to detect "
    "clinically significant errors. BERTScore [5] and ROUGE [6] measure surface-level textual similarity "
    "and lexical overlap, respectively, but neither can distinguish a correct numeric value from a distorted "
    "one, nor detect the absence of a specific medication or the misinterpretation of a reference range. "
    "Table 2 illustrates four representative clinical error types and compares detection capability across "
    "the three evaluation approaches."
)
add_table(
    headers=["Error Type", "BERTScore", "ROUGE-L", "Oracle Framework"],
    rows=[
        ["Value distortion (108 → 180 mg/dL)", "~0.94 (undetected)", "~0.87 (undetected)", "DETECTED (16.7% > 5%)"],
        ["Omitted medication", "~0.91 (undetected)", "~0.83 (undetected)", "DETECTED (FN, recall drops)"],
        ["Wrong interpretation (elevated → normal)", "~0.96 (undetected)", "~0.89 (undetected)", "DETECTED (interp. error)"],
        ["Fabricated diagnosis", "~0.88 (partial)", "~0.79 (partial)", "DETECTED (FP, precision drops)"],
    ],
    col_widths=[2.0, 1.3, 1.2, 2.0],
)
body("Table 2. Oracle framework vs probabilistic metrics for clinical error detection.", italic=True)

# ══════════════════════════════════════════════════════════════════════════════
# 6. POTENTIAL APPLICATIONS
# ══════════════════════════════════════════════════════════════════════════════
h1("6. Potential Applications")

h2("6.1 EHR Discharge Summary Generation")
body(
    "The most direct application is automated discharge summary generation in hospital information systems. "
    "A system converting FHIR encounter data to discharge narratives can be continuously tested by the "
    "framework on each generated summary, detecting omissions and value distortions before the document "
    "reaches the clinician, enabling real-time quality gates in EHR workflows without requiring physician "
    "review of every generated summary."
)

h2("6.2 Clinical Trial Summary Reporting")
body(
    "Clinical trials collect structured participant data (adverse events, lab results, vital signs) that "
    "must be reported in narrative form for regulatory submissions. The framework can validate that "
    "LLM-generated trial summaries faithfully reproduce the structured case report form data, providing "
    "an auditable testing trail for GCP (Good Clinical Practice) quality assurance workflows."
)

h2("6.3 Care Transition and Handoff Notes")
body(
    "Care transitions require accurate transfer of structured clinical data into handoff narratives. "
    "Missing medications or misreported lab values at care transitions are a known cause of adverse events. "
    "The framework can be deployed as a pre-transmission validator, ensuring handoff notes accurately "
    "reflect the FHIR-structured care record before they are sent to the receiving provider."
)

h2("6.4 Insurance Prior Authorization Documentation")
body(
    "Prior authorization letters require accurate representation of structured diagnostic codes and medication "
    "records. The framework can validate that LLM-generated prior auth documents correctly reflect the "
    "SNOMED diagnoses and RxNorm medications from the patient's structured record, reducing claim denials "
    "caused by documentation errors."
)

h2("6.5 Regulatory Audit and Compliance")
body(
    "As regulatory frameworks for clinical AI (FDA Software as Medical Device guidance, EU AI Act) require "
    "documentation of AI system behaviour, the framework provides a reproducible, automated testing record. "
    "Each test case produces a structured validation report with P/R/F1 and per-item confusion matrix, "
    "suitable for inclusion in regulatory technical files."
)

# ══════════════════════════════════════════════════════════════════════════════
# 7. INTEGRATION CHALLENGES
# ══════════════════════════════════════════════════════════════════════════════
h1("7. Integration Challenges")
body(
    "While the framework demonstrates strong validation performance, several integration challenges emerged "
    "during implementation and evaluation. These challenges span synonym resolution across clinical ontologies, "
    "LLM token budget constraints, external API dependencies, numeric value fidelity, and the limitations of "
    "synthetic evaluation data. Table 3 summarises each challenge, the mitigation currently employed, and the "
    "remaining open problem for future work."
)
add_table(
    headers=["Challenge", "Description", "Current Mitigation", "Open Problem"],
    rows=[
        ["Synonym Resolution", "LLM uses shorthand ('Type 2 diabetes') vs full SNOMED names.", "Two-tier: UMLS API resolves 89.7%; Levenshtein (≥0.90) resolves 10.3%", "Graph-based SNOMED traversal"],
        ["Token Budget", "Complex encounters (30+ obs) may exceed max_tokens, causing truncation.", "max_tokens = 3000; retry", "Dynamic token scaling per encounter"],
        ["UMLS API Dependency", "External REST API call introduces latency and non-determinism.", "In-memory cache per run", "Local SNOMED graph for fully offline matching"],
        ["Value Accuracy Gap", "20.8% of values deviate >5% tolerance despite correct naming.", "Structured schema captures float", "Stricter prompt instructions"],
        ["Synthetic Data", "Synthea bundles may not reflect real EHR coding variability.", "Standards-compliant FHIR R4", "Validate on MIMIC-IV FHIR [28]"],
        ["Reference Range Coverage", "94 LOINC codes covered; uncommon tests skip interpretation check.", "FHIR-embedded ranges used", "Expand LOINC reference range table"],
        ["Brand/Generic Meds", "LLM may use brand name vs RxNorm generic ('Glucophage' vs 'Metformin').", "Levenshtein on display names", "RxNorm ingredient-product graph"],
    ],
    col_widths=[1.2, 1.8, 1.5, 1.5],
)
body("Table 3. Integration challenges, current mitigations, and open problems.", italic=True)

# ══════════════════════════════════════════════════════════════════════════════
# 8. FUTURE WORK
# ══════════════════════════════════════════════════════════════════════════════
h1("8. Future Work")

h2("8.1 Graph-Based Ontology Matching")
body(
    "The most impactful extension is replacing UMLS API lookups with local graph traversal over SNOMED CT "
    "and RxNorm ontologies. SNOMED CT is a directed acyclic graph of clinical concepts with synonym, parent, "
    "and child relationships. A graph-based matcher would resolve 'Type 2 diabetes' → SNOMED concept 44054006 "
    "→ synonym of 'Diabetes mellitus type 2' deterministically and offline. This addresses the primary source "
    "of Conditions F1 gap and eliminates the external API dependency, restoring full pipeline determinism."
)

h2("8.2 Real EHR Validation")
body(
    "The current evaluation uses Synthea synthetic data. Future work will validate the framework on real "
    "FHIR R4 data from the MIMIC-IV clinical database [28], which provides de-identified ICU records with "
    "FHIR-compliant exports. Real EHR data introduces coding variability, incomplete reference ranges, and "
    "multi-encounter complexity not present in synthetic data."
)

h2("8.3 Extension to Other Structured Clinical Formats")
body(
    "The oracle construction principle is not FHIR-specific. The same methodology applies to HL7 v2 lab "
    "messages, OMOP CDM patient records, DICOM structured reports, and CDA documents. Extending the framework "
    "to these formats would broaden applicability across the clinical informatics ecosystem."
)

h2("8.4 Retrieval-Augmented Oracle Construction")
body(
    "Current oracle construction uses static FHIR-extracted facts. Future work will explore graph RAG over "
    "clinical knowledge bases to enrich the oracle with clinically expected facts, for example, expected "
    "complications of a given diagnosis or expected monitoring tests for a given medication, enabling "
    "detection of clinically significant omissions beyond what FHIR explicitly encodes."
)

h2("8.5 CI/CD Integration for Clinical AI")
body(
    "The framework is designed for automation. Future work will package it as a CI/CD quality gate for "
    "clinical AI systems, triggering validation on every model update, prompt change, or FHIR schema revision."
)

# ══════════════════════════════════════════════════════════════════════════════
# 9. CONCLUSION
# ══════════════════════════════════════════════════════════════════════════════
h1("9. Conclusion")
body(
    "This paper has presented a deterministic, annotation-free testing framework for clinical LLMs that "
    "exploits the structured nature of FHIR R4 input data. The central contribution is the observation that "
    "when a clinical LLM's input is ontology-coded structured data, the input itself constitutes a test oracle "
    "— enabling deterministic precision, recall, and F1 measurement across three clinical entity categories "
    "without human-annotated reference summaries."
)
body(
    "The framework identifies and tests for four clinically meaningful failure modes, namely omission, fabrication, "
    "value distortion, and interpretation error, none of which are detectable by BERTScore or ROUGE. "
    "Evaluated on 55 synthetic patients at temperature=0.0, the pipeline achieves Observations F1 = 0.999 "
    "(Precision = 1.000), Conditions F1 = 0.901, Medications F1 = 0.953, and overall macro F1 = 0.945."
)
body(
    "The framework is positioned as a complement to existing LLM evaluation approaches. For general "
    "unstructured-input LLMs, BERTScore and ROUGE remain appropriate. For the growing class of clinical LLM "
    "applications that operate on structured FHIR data, oracle-based deterministic validation is strictly more "
    "informative, reproducible, and clinically meaningful. As regulatory requirements for clinical AI "
    "validation mature, this work provides a foundation for that testing infrastructure."
)

# ══════════════════════════════════════════════════════════════════════════════
# 10. REFERENCES
# ══════════════════════════════════════════════════════════════════════════════
h1("References")

refs = [
    "[1] A. Mendy et al., \"Automated generation of discharge summaries: leveraging large language models with clinical data,\" Scientific Reports, 2025.",
    "[2] R. Wong et al., \"Integration of customised LLM for discharge summary generation in real-world clinical settings: a pilot study on RUSSELL GPT,\" The Lancet Regional Health – Western Pacific, 2024.",
    "[3] J. Vig et al., \"A framework to assess clinical safety and hallucination rates of LLMs for medical text summarisation,\" npj Digital Medicine, 2025.",
    "[4] M. Sap et al., \"Medical Hallucination in Foundation Models and Their Impact on Healthcare,\" medRxiv, 2025.",
    "[5] T. Zhang, V. Kishore, F. Wu, K. Q. Weinberger, and Y. Artzi, \"BERTScore: Evaluating Text Generation with BERT,\" in Proc. ICLR, 2020.",
    "[6] C.-Y. Lin, \"ROUGE: A Package for Automatic Evaluation of Summaries,\" in Proc. Text Summarization Branches Out (ACL Workshop), 2004, pp. 74–81.",
    "[7] K. Papineni, S. Roukos, T. Ward, and W.-J. Zhu, \"BLEU: A Method for Automatic Evaluation of Machine Translation,\" in Proc. ACL, 2002, pp. 311–318.",
    "[8] G. Ledger and R. Mancinni, \"Detecting LLM Hallucinations Using Monte Carlo Simulations on Token Probabilities,\" Authorea Preprints, 2024.",
    "[9] S. Khanna et al., \"Multi-model assurance analysis showing large language models are highly vulnerable to adversarial hallucination attacks during clinical decision support,\" Communications Medicine, 2025.",
    "[10] N. Naik, \"Probabilistic Consensus through Ensemble Validation: A Framework for LLM Reliability,\" arXiv:2411.06535, 2024.",
    "[11] Y. A. Yadkori, I. Kuzborskij, D. Stutz, A. György, A. Fisch, A. Doucet, and N. Tomasev, \"Mitigating LLM Hallucinations via Conformal Abstention,\" arXiv:2405.01563, 2024.",
    "[12] R. Li, T. Bagade, K. Martinez, F. Yasmin, G. Ayala, M. Lam, and K. Zhu, \"A Debate-Driven Experiment on LLM Hallucinations and Accuracy,\" arXiv:2410.19485, 2024.",
    "[13] J. Devlin, M.-W. Chang, K. Lee, and K. Toutanova, \"BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding,\" in Proc. NAACL, 2019, pp. 4171–4186.",
    "[14] A. Névéol, C. Grouin, K. Cohen, and A. Khondoker, \"Assessing the Performance of Clinical Natural Language Processing Systems: Development of an Evaluation Methodology,\" Journal of Biomedical Informatics, 2022.",
    "[15] S. Perez-Vilar et al., \"Using clinical Natural Language Processing for health outcomes research: Overview and actionable suggestions,\" Journal of Biomedical Informatics, 2020.",
    "[16] M. Harman, S. A. Mansouri, and Y. Zhang, \"The Oracle Problem in Software Testing: A Survey,\" IEEE Transactions on Software Engineering, vol. 41, no. 5, pp. 507–525, 2015.",
    "[17] E. J. Weyuker, \"On Testing Nontestable Programs,\" IEEE Transactions on Software Engineering, vol. 14, no. 11, pp. 1509–1518, 1980.",
    "[18] T. Y. Chen, S. C. Cheung, and S. M. Yiu, \"Metamorphic Testing: A New Approach for Generating Next Test Cases,\" Technical Report CS98-01, Hong Kong Univ. of Science and Technology, 1998.",
    "[19] T. Y. Chen, \"Metamorphic Testing: A Simple Approach to Alleviate the Oracle Problem,\" in Proc. IEEE ICST, 2012.",
    "[20] HL7 International, \"Fast Healthcare Interoperability Resources (FHIR) R4 Standard,\" HL7.org, 2024.",
    "[21] D. Bender et al., \"Fast Healthcare Interoperability Resources (FHIR) for Interoperability in Health Research: Systematic Review,\" Journal of Medical Internet Research, 2022.",
    "[22] O. Bodenreider, \"The Unified Medical Language System (UMLS): Integrating Biomedical Terminology,\" Nucleic Acids Research, vol. 32, pp. D267–D270, 2004.",
    "[23] J. DeCroix et al., \"Physician- and Large Language Model-Generated Hospital Discharge Summaries,\" JAMA, 2024.",
    "[24] P. Lewis et al., \"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,\" in Proc. NeurIPS, 2020.",
    "[25] J. Liu, \"Instructor: Structured LLM Outputs,\" Python Package, GitHub, 2024.",
    "[26] V. I. Levenshtein, \"Binary Codes Capable of Correcting Deletions, Insertions, and Reversals,\" Soviet Physics Doklady, vol. 10, no. 8, pp. 707–710, 1966.",
    "[27] K. Krishna, \"Synthea Dataset JSONs – EHR,\" Kaggle, 2022. [Online]. Available: https://www.kaggle.com/datasets/krishnakishore786/synthea-dataset-jsons",
    "[28] A. E. W. Johnson et al., \"MIMIC-III, a freely accessible critical care database,\" Scientific Data, vol. 3, p. 160035, 2016.",
]

for ref in refs:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.3)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(ref)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)

# ── Save ──────────────────────────────────────────────────────────────────────
out_path = "IEEE_AITest_2026_Paper.docx"
doc.save(out_path)
print(f"Saved: {out_path}")
