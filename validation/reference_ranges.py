"""
Standard clinical reference ranges by LOINC code.
Source: standard adult reference ranges per clinical laboratory guidelines.
Used to supplement FHIR Observations that lack a referenceRange element.
"""

# {loinc_code: {"low": float, "high": float, "unit": str, "display": str}}
STANDARD_REFERENCE_RANGES: dict = {
    # Complete Blood Count (CBC)
    "6690-2":  {"low": 4.5,   "high": 11.0,  "unit": "K/uL",  "display": "Leukocytes (WBC)"},
    "789-8":   {"low": 4.5,   "high": 5.9,   "unit": "M/uL",  "display": "Erythrocytes (RBC)"},
    "718-7":   {"low": 12.0,  "high": 17.5,  "unit": "g/dL",  "display": "Hemoglobin"},
    "4544-3":  {"low": 36.0,  "high": 52.0,  "unit": "%",     "display": "Hematocrit"},
    "787-2":   {"low": 80.0,  "high": 100.0, "unit": "fL",    "display": "MCV"},
    "785-6":   {"low": 27.0,  "high": 33.0,  "unit": "pg",    "display": "MCH"},
    "786-4":   {"low": 32.0,  "high": 36.0,  "unit": "g/dL",  "display": "MCHC"},
    "788-0":   {"low": 11.5,  "high": 14.5,  "unit": "%",     "display": "RDW"},
    "777-3":   {"low": 150.0, "high": 400.0, "unit": "K/uL",  "display": "Platelets"},
    "32207-3": {"low": 7.5,   "high": 12.5,  "unit": "fL",    "display": "Platelet Distribution Width"},
    "32623-1": {"low": 7.5,   "high": 12.5,  "unit": "fL",    "display": "MPV"},

    # Neutrophils / Differential
    "770-7":   {"low": 40.0,  "high": 74.0,  "unit": "%",     "display": "Neutrophils %"},
    "736-9":   {"low": 20.0,  "high": 40.0,  "unit": "%",     "display": "Lymphocytes %"},
    "5905-5":  {"low": 2.0,   "high": 10.0,  "unit": "%",     "display": "Monocytes %"},
    "713-8":   {"low": 1.0,   "high": 6.0,   "unit": "%",     "display": "Eosinophils %"},
    "706-2":   {"low": 0.0,   "high": 2.0,   "unit": "%",     "display": "Basophils %"},

    # Basic Metabolic Panel
    "2339-0":  {"low": 70.0,  "high": 100.0, "unit": "mg/dL", "display": "Glucose"},
    "3094-0":  {"low": 7.0,   "high": 20.0,  "unit": "mg/dL", "display": "BUN"},
    "2160-0":  {"low": 0.6,   "high": 1.2,   "unit": "mg/dL", "display": "Creatinine"},
    "17861-6": {"low": 8.5,   "high": 10.5,  "unit": "mg/dL", "display": "Calcium"},
    "2951-2":  {"low": 136.0, "high": 145.0, "unit": "mEq/L", "display": "Sodium"},
    "2823-3":  {"low": 3.5,   "high": 5.0,   "unit": "mEq/L", "display": "Potassium"},
    "2075-0":  {"low": 98.0,  "high": 107.0, "unit": "mEq/L", "display": "Chloride"},
    "1963-8":  {"low": 22.0,  "high": 29.0,  "unit": "mEq/L", "display": "Bicarbonate"},

    # Comprehensive Metabolic Panel (liver)
    "1742-6":  {"low": 7.0,   "high": 40.0,  "unit": "U/L",   "display": "ALT"},
    "1920-8":  {"low": 10.0,  "high": 40.0,  "unit": "U/L",   "display": "AST"},
    "6768-6":  {"low": 44.0,  "high": 147.0, "unit": "U/L",   "display": "Alkaline Phosphatase"},
    "1975-2":  {"low": 0.1,   "high": 1.2,   "unit": "mg/dL", "display": "Total Bilirubin"},
    "2885-2":  {"low": 6.0,   "high": 8.3,   "unit": "g/dL",  "display": "Total Protein"},
    "1751-7":  {"low": 3.5,   "high": 5.0,   "unit": "g/dL",  "display": "Albumin"},

    # Lipid Panel
    "2093-3":  {"low": 0.0,   "high": 200.0, "unit": "mg/dL", "display": "Total Cholesterol"},
    "2571-8":  {"low": 0.0,   "high": 150.0, "unit": "mg/dL", "display": "Triglycerides"},
    "2085-9":  {"low": 40.0,  "high": 999.0, "unit": "mg/dL", "display": "HDL Cholesterol"},
    "13457-7": {"low": 0.0,   "high": 100.0, "unit": "mg/dL", "display": "LDL Cholesterol"},
    "18262-6": {"low": 0.0,   "high": 130.0, "unit": "mg/dL", "display": "LDL (calculated)"},

    # Thyroid
    "3016-3":  {"low": 0.4,   "high": 4.0,   "unit": "mIU/L", "display": "TSH"},
    "3024-7":  {"low": 0.8,   "high": 1.8,   "unit": "ng/dL", "display": "Free T4"},
    "3051-0":  {"low": 2.3,   "high": 4.2,   "unit": "pg/mL", "display": "Free T3"},

    # HbA1c
    "4548-4":  {"low": 0.0,   "high": 5.7,   "unit": "%",     "display": "HbA1c"},

    # Renal / Electrolytes
    "33914-3": {"low": 60.0,  "high": 999.0, "unit": "mL/min/1.73m2", "display": "eGFR"},
    "2947-0":  {"low": 136.0, "high": 145.0, "unit": "mEq/L", "display": "Sodium (POC)"},

    # Cardiac
    "10839-9": {"low": 0.0,   "high": 0.04,  "unit": "ng/mL", "display": "Troponin I"},
    "42757-5": {"low": 0.0,   "high": 100.0, "unit": "pg/mL", "display": "BNP"},

    # Inflammatory
    "1988-5":  {"low": 0.0,   "high": 10.0,  "unit": "mg/L",  "display": "CRP"},
    "4537-7":  {"low": 0.0,   "high": 20.0,  "unit": "mm/hr", "display": "ESR"},

    # Iron Studies
    "2498-4":  {"low": 60.0,  "high": 170.0, "unit": "ug/dL", "display": "Iron"},
    "2276-4":  {"low": 12.0,  "high": 300.0, "unit": "ng/mL", "display": "Ferritin"},

    # Coagulation
    "5902-2":  {"low": 11.0,  "high": 13.5,  "unit": "s",     "display": "PT"},
    "6301-6":  {"low": 0.8,   "high": 1.1,   "unit": "ratio", "display": "INR"},
    "3173-2":  {"low": 25.0,  "high": 35.0,  "unit": "s",     "display": "PTT"},

    # Vital Signs (typical adult ranges)
    "8480-6":  {"low": 90.0,  "high": 120.0, "unit": "mmHg",  "display": "Systolic BP"},
    "8462-4":  {"low": 60.0,  "high": 80.0,  "unit": "mmHg",  "display": "Diastolic BP"},
    "8867-4":  {"low": 60.0,  "high": 100.0, "unit": "beats/min", "display": "Heart Rate"},
    "9279-1":  {"low": 12.0,  "high": 20.0,  "unit": "breaths/min", "display": "Respiratory Rate"},
    "8310-5":  {"low": 36.1,  "high": 37.2,  "unit": "°C",    "display": "Body Temperature"},
    "2708-6":  {"low": 95.0,  "high": 100.0, "unit": "%",     "display": "O2 Saturation"},
    "59408-5": {"low": 95.0,  "high": 100.0, "unit": "%",     "display": "SpO2"},

    # Body measurements
    "39156-5": {"low": 18.5,  "high": 24.9,  "unit": "kg/m2", "display": "BMI"},
}


def enrich_reference_ranges(observations: list) -> list:
    """
    For observations with missing reference ranges (low/high = None),
    look up standard reference ranges by LOINC code and fill them in.
    Returns a new list of observations with enriched reference ranges.
    """
    enriched = []
    for obs in observations:
        obs_copy = dict(obs)
        ref = obs_copy.get("reference_range", {"low": None, "high": None})

        if ref.get("low") is None or ref.get("high") is None:
            loinc = obs_copy.get("loinc_code", "")
            standard = STANDARD_REFERENCE_RANGES.get(loinc)
            if standard:
                obs_copy["reference_range"] = {
                    "low": standard["low"],
                    "high": standard["high"],
                }
                obs_copy["reference_range_source"] = "standard_loinc_lookup"

        enriched.append(obs_copy)
    return enriched


if __name__ == "__main__":
    print(f"Reference ranges defined for {len(STANDARD_REFERENCE_RANGES)} LOINC codes")
