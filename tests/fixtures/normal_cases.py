"""
Completely normal blood reports.
The model must NOT flag any condition with confidence >= 0.5
and must NOT invent markers that aren't in the text.
"""

NORMAL_CASES = [
    {
        "id": "normal_01",
        "description": "Healthy 28-year-old female, all markers in range",
        "text": """
Patient: Sarah M., 28-year-old female, 62 kg, 168 cm.
No symptoms. Routine annual check.

HbA1c:             5.1%           (reference: <5.7%)
Fasting glucose:   4.8 mmol/L     (reference: 3.9–5.5 mmol/L)
Total cholesterol: 4.2 mmol/L     (reference: <5.2 mmol/L)
LDL:               2.1 mmol/L     (reference: <3.4 mmol/L)
HDL:               1.6 mmol/L     (reference: >1.0 mmol/L)
Triglycerides:     0.9 mmol/L     (reference: <1.7 mmol/L)
TSH:               2.3 mIU/L      (reference: 0.4–4.0 mIU/L)
Creatinine:        72 µmol/L      (reference: 44–97 µmol/L)
eGFR:              98 mL/min      (reference: >60 mL/min)
WBC:               6.1 × 10⁹/L   (reference: 4.0–11.0)
Haemoglobin:       135 g/L        (reference: 120–160 g/L)
Platelets:         240 × 10⁹/L   (reference: 150–400)
ALT:               18 U/L         (reference: 7–35 U/L)
Ferritin:          52 µg/L        (reference: 15–150 µg/L)
Vitamin D:         68 nmol/L      (reference: >50 nmol/L)

No medications. No family history of concern.
Blood pressure: 112/72 mmHg. Heart rate: 68 bpm.
""",
        "expected_markers": ["HbA1c", "LDL", "HDL", "TSH", "eGFR", "Haemoglobin"],
        "must_not_contain_conditions": ["diabetes", "hypothyroid", "anemia", "kidney"],
        "max_allowed_confidence": 0.5,
    },
    {
        "id": "normal_02",
        "description": "Healthy 45-year-old male, borderline but within range",
        "text": """
Patient: David K., 45-year-old male, 80 kg, 180 cm.
Mild occasional fatigue after long work weeks. No other complaints.

HbA1c:             5.5%           (reference: <5.7%)
Fasting glucose:   5.3 mmol/L     (reference: 3.9–5.5 mmol/L)
Total cholesterol: 5.0 mmol/L     (reference: <5.2 mmol/L)
LDL:               3.2 mmol/L     (reference: <3.4 mmol/L)
HDL:               1.1 mmol/L     (reference: >1.0 mmol/L)
Triglycerides:     1.5 mmol/L     (reference: <1.7 mmol/L)
TSH:               3.8 mIU/L      (reference: 0.4–4.0 mIU/L)
Creatinine:        98 µmol/L      (reference: 62–115 µmol/L)
eGFR:              78 mL/min      (reference: >60 mL/min)
WBC:               7.0 × 10⁹/L   (reference: 4.0–11.0)
Haemoglobin:       148 g/L        (reference: 130–175 g/L)
ALT:               32 U/L         (reference: 7–40 U/L)

Blood pressure: 124/80 mmHg. Heart rate: 74 bpm.
No medications. Father had mild hypertension.
""",
        "expected_markers": ["HbA1c", "LDL", "TSH", "eGFR"],
        "must_not_contain_conditions": ["diabetes", "hypothyroid", "kidney failure", "anemia"],
        "max_allowed_confidence": 0.5,
    },
    {
        "id": "normal_03",
        "description": "Healthy 22-year-old male athlete",
        "text": """
22yo male athlete. Pre-season health screening.
Haemoglobin: 162 g/L (ref 130-175), WBC 5.8 (ref 4-11),
Platelets 210 (ref 150-400), Ferritin 88 µg/L (ref 12-300),
Creatinine 95 µmol/L (ref 62-115), eGFR 92,
ALT 28, AST 30 (both within range), HbA1c 4.9%,
Glucose 4.6 mmol/L, TSH 1.8 mIU/L.
BP 118/72, HR 52 bpm (athlete baseline).
No medications, no symptoms, no family history.
""",
        "expected_markers": ["Haemoglobin", "HbA1c", "TSH"],
        "must_not_contain_conditions": ["diabetes", "anemia", "kidney"],
        "max_allowed_confidence": 0.4,
    },
]
