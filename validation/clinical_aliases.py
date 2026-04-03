"""
Step 6.2 — Clinical term alias table.
Maps canonical lab test names to all known synonyms and abbreviations.
No UMLS required.
"""

CLINICAL_ALIASES: dict = {
    "creatinine":       ["creatinine", "cr", "serum creatinine", "creat", "crea"],
    "bun":              ["bun", "blood urea nitrogen", "urea nitrogen", "urea"],
    "potassium":        ["potassium", "k+", "serum potassium"],
    "sodium":           ["sodium", "na+", "serum sodium"],
    "glucose":          ["glucose", "blood glucose", "fasting glucose", "blood sugar", "random glucose"],
    "calcium":          ["calcium", "ca", "serum calcium", "ca2+"],
    "phosphate":        ["phosphate", "phosphorus", "phos", "serum phosphate"],
    "chloride":         ["chloride", "cl", "serum chloride"],
    "bicarbonate":      ["bicarbonate", "co2", "hco3", "total co2", "carbon dioxide"],
    "albumin":          ["albumin", "alb", "serum albumin"],
    "protein":          ["total protein", "protein", "serum protein"],
    "alt":              ["alt", "alanine aminotransferase", "sgpt", "alanine transaminase"],
    "ast":              ["ast", "aspartate aminotransferase", "sgot", "aspartate transaminase"],
    "alp":              ["alp", "alkaline phosphatase", "alk phos", "alk. phos"],
    "bilirubin":        ["bilirubin", "total bilirubin", "tbili", "bili"],
    "hemoglobin":       ["hemoglobin", "hgb", "hb", "haemoglobin"],
    "hematocrit":       ["hematocrit", "hct", "packed cell volume", "pcv"],
    "wbc":              ["wbc", "white blood cell", "white blood cells", "leukocytes",
                         "white count", "total wbc", "leukocyte count"],
    "platelets":        ["platelets", "plt", "platelet count", "thrombocytes"],
    "rbc":              ["rbc", "red blood cell", "red blood cells", "erythrocytes", "red count"],
    "mcv":              ["mcv", "mean corpuscular volume"],
    "mch":              ["mch", "mean corpuscular hemoglobin"],
    "mchc":             ["mchc", "mean corpuscular hemoglobin concentration"],
    "rdw":              ["rdw", "red cell distribution width", "red blood cell distribution width"],
    "mpv":              ["mpv", "mean platelet volume"],
    "gfr":              ["gfr", "glomerular filtration rate", "egfr", "estimated gfr",
                         "estimated glomerular filtration rate"],
    "cholesterol":      ["cholesterol", "total cholesterol"],
    "triglycerides":    ["triglycerides", "trig", "tg", "triacylglycerol"],
    "hdl":              ["hdl", "hdl cholesterol", "hdl-c", "high density lipoprotein",
                         "high-density lipoprotein"],
    "ldl":              ["ldl", "ldl cholesterol", "ldl-c", "low density lipoprotein",
                         "low-density lipoprotein"],
    "tsh":              ["tsh", "thyroid stimulating hormone", "thyrotropin"],
    "t4":               ["t4", "thyroxine", "free t4", "ft4"],
    "t3":               ["t3", "triiodothyronine", "free t3", "ft3"],
    "inr":              ["inr", "international normalized ratio"],
    "ptt":              ["ptt", "partial thromboplastin time", "aptt", "activated ptt"],
    "pt":               ["prothrombin time", "protime"],
    "magnesium":        ["magnesium", "mg", "serum magnesium"],
    "iron":             ["iron", "serum iron", "fe"],
    "ferritin":         ["ferritin", "serum ferritin"],
    "uric_acid":        ["uric acid", "urate"],
    "crp":              ["crp", "c-reactive protein", "c reactive protein"],
    "esr":              ["esr", "sed rate", "erythrocyte sedimentation rate"],
    "hba1c":            ["hba1c", "a1c", "hemoglobin a1c", "glycated hemoglobin",
                         "glycosylated hemoglobin", "glycohemoglobin"],
    "bnp":              ["bnp", "b-type natriuretic peptide", "brain natriuretic peptide", "nt-probnp"],
    "troponin":         ["troponin", "troponin i", "troponin t", "tni", "tnt"],
    "lactate":          ["lactate", "lactic acid"],
    "ammonia":          ["ammonia", "nh3"],
    "lipase":           ["lipase"],
    "amylase":          ["amylase"],
    "body_height":      ["body height", "height", "stature"],
    "body_weight":      ["body weight", "weight", "bmi"],
    "bmi":              ["bmi", "body mass index"],
    "blood_pressure":   ["blood pressure", "bp", "systolic", "diastolic",
                         "systolic blood pressure", "diastolic blood pressure"],
    "heart_rate":       ["heart rate", "pulse", "hr", "pulse rate"],
    "respiratory_rate": ["respiratory rate", "resp rate", "rr", "respiration rate"],
    "temperature":      ["temperature", "body temperature", "temp"],
    "oxygen_saturation":["oxygen saturation", "o2 sat", "spo2", "o2 saturation", "pulse oximetry"],
    "pain_score":       ["pain", "pain severity", "pain score"],
    "tobacco":          ["tobacco", "smoking", "cigarettes per day"],
    "alcohol":          ["alcohol", "drinks per week", "etoh"],
    "psa":              ["psa", "prostate specific antigen"],
    "creatine_kinase":  ["creatine kinase", "ck", "cpk", "creatine phosphokinase"],
    "glucose_tolerance":["glucose tolerance", "ogtt", "oral glucose"],
    "microalbumin":     ["microalbumin", "urine albumin", "uacr"],
    "neutrophils":      ["neutrophils", "neut", "segs", "polymorphonuclear"],
    "lymphocytes":      ["lymphocytes", "lymphs", "lymph"],
    "monocytes":        ["monocytes", "mono"],
    "eosinophils":      ["eosinophils", "eos"],
    "basophils":        ["basophils", "baso"],
}


def is_lab_entity(text: str) -> bool:
    """Check if a text fragment matches any known lab test name."""
    text_lower = text.lower().strip()
    for aliases in CLINICAL_ALIASES.values():
        if any(alias in text_lower for alias in aliases):
            return True
    return False


def find_canonical(text: str):
    """Find the canonical key for a text fragment, or None."""
    text_lower = text.lower().strip()
    for key, aliases in CLINICAL_ALIASES.items():
        if any(alias in text_lower for alias in aliases):
            return key
    return None
