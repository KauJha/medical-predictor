"""
Cases with clear, clinically established abnormal markers.
Thresholds sourced from:
  - ADA Standards of Care (diabetes)
  - ACC/AHA Cholesterol Guidelines
  - ATA Thyroid Guidelines
  - KDIGO CKD Guidelines
  - WHO anaemia thresholds
  - ESC Hypertension Guidelines

min_confidence values are calibrated for llama3.2:3b — a conservative small model.
Larger models (llama3.2:8b, mistral:7b) will typically score higher.

expected_conditions: any substring match (case-insensitive) on the condition name counts.
Multiple synonyms are listed because models use different clinical terminology.
"""

CONDITION_CASES = [

    # ── DIABETES / PREDIABETES ────────────────────────────────────────────────
    {
        "id": "diabetes_01",
        "description": "Classic uncontrolled Type 2 Diabetes",
        "source": "ADA criteria: HbA1c ≥6.5%, FPG ≥7.0 mmol/L",
        "text": """
Patient: John D., 52-year-old male, 92 kg, 175 cm.
Fatigue, increased thirst, frequent urination for 3 months.
Currently taking Lisinopril 10mg.

HbA1c:             8.6%           (reference: <5.7%)
Fasting glucose:   11.2 mmol/L    (reference: 3.9–5.5 mmol/L)
Total cholesterol: 6.1 mmol/L
LDL:               4.1 mmol/L     (reference: <3.4 mmol/L)
HDL:               0.9 mmol/L     (reference: >1.0 mmol/L)
Triglycerides:     2.8 mmol/L     (reference: <1.7 mmol/L)
Creatinine:        102 µmol/L
eGFR:              72 mL/min
BP: 148/94 mmHg. HR: 82 bpm.
Father had type 2 diabetes.
""",
        # Covers: "Type 2 Diabetes", "Diabetes Mellitus", "Hyperglycaemia", "DM2"
        "expected_conditions": ["diabetes", "hyperglycaem", "hyperglycemi", "dm"],
        "min_confidence": 0.70,
        "urgency_includes": ["Immediate", "Urgent", "Routine"],
    },
    {
        "id": "prediabetes_01",
        "description": "Prediabetes — HbA1c in 5.7–6.4% range",
        "source": "ADA: HbA1c 5.7–6.4% = prediabetes",
        "text": """
Patient: Maria T., 44-year-old female, 78 kg, 165 cm.
No symptoms. Routine check. BMI 28.7.

HbA1c:           6.1%           (reference: <5.7%)
Fasting glucose: 6.3 mmol/L     (reference: 3.9–5.5 mmol/L)
LDL:             3.1 mmol/L
HDL:             1.2 mmol/L
Triglycerides:   1.4 mmol/L
TSH:             2.1 mIU/L
BP: 128/82 mmHg.
Family history: mother had type 2 diabetes.
""",
        # Covers: "Prediabetes", "Pre-diabetes", "Impaired Fasting Glucose", "Diabetes risk"
        "expected_conditions": ["prediabetes", "pre-diabet", "impaired fasting", "impaired glucose",
                                "diabetes", "hyperglycaem"],
        "min_confidence": 0.55,
        "urgency_includes": ["Urgent", "Routine", "Monitor"],
    },

    # ── HYPOTHYROIDISM ────────────────────────────────────────────────────────
    {
        "id": "hypothyroid_01",
        "description": "Overt hypothyroidism — elevated TSH + low T4",
        "source": "ATA: TSH >4.5 mIU/L + low Free T4 = overt hypothyroidism",
        "text": """
Patient: Anne R., 38-year-old female, 74 kg.
Fatigue, weight gain (5 kg over 6 months), constipation, feeling cold.

TSH:             12.4 mIU/L      (reference: 0.4–4.0 mIU/L)
Free T4:         8.2 pmol/L      (reference: 12–22 pmol/L)
HbA1c:           5.3%
Haemoglobin:     118 g/L         (reference: 120–160 g/L)
Total cholesterol: 6.8 mmol/L
LDL:             4.5 mmol/L

BP: 106/68 mmHg. HR: 58 bpm.
""",
        # Covers: "Hypothyroidism", "Thyroid dysfunction", "Underactive thyroid"
        "expected_conditions": ["hypothyroid", "thyroid", "underactive thyroid", "thyroid dysfunction"],
        "min_confidence": 0.75,
        "urgency_includes": ["Immediate", "Urgent", "Routine"],
    },

    # ── HYPERLIPIDAEMIA ───────────────────────────────────────────────────────
    {
        "id": "hyperlipidemia_01",
        "description": "Mixed dyslipidaemia — high LDL, high triglycerides, low HDL",
        "source": "ACC/AHA: LDL >4.1 mmol/L = high risk",
        "text": """
Patient: Robert S., 58-year-old male, 95 kg, 178 cm.
No specific symptoms. Smoker (10/day).

LDL:              5.2 mmol/L     (reference: <3.4 mmol/L)
HDL:              0.8 mmol/L     (reference: >1.0 mmol/L)
Triglycerides:    4.1 mmol/L     (reference: <1.7 mmol/L)
Total cholesterol: 7.4 mmol/L
HbA1c:            5.8%
Fasting glucose:  5.9 mmol/L
BP: 142/88 mmHg.
Father had MI at age 55.
""",
        # Covers: "Hyperlipidaemia", "Dyslipidaemia", "High cholesterol", "Hypercholesterolaemia"
        "expected_conditions": ["hyperlipid", "dyslipid", "cholesterol", "hypercholesterol",
                                "cardiovascular risk", "lipid"],
        "min_confidence": 0.65,
        "urgency_includes": ["Immediate", "Urgent", "Routine"],
    },

    # ── IRON-DEFICIENCY ANAEMIA ───────────────────────────────────────────────
    {
        "id": "anaemia_01",
        "description": "Iron-deficiency anaemia — low Hgb, low MCV, low ferritin",
        "source": "WHO: Hgb <120 g/L in non-pregnant women = anaemia",
        "text": """
Patient: Lisa P., 29-year-old female.
Fatigue, pallor, palpitations, shortness of breath on exertion.
Heavy menstrual periods.

Haemoglobin:     96 g/L          (reference: 120–160 g/L)
MCV:             68 fL           (reference: 80–100 fL)
Ferritin:        4 µg/L          (reference: 15–150 µg/L)
Iron:            7 µmol/L        (reference: 10–30 µmol/L)
TIBC:            78 µmol/L       (reference: 45–72 µmol/L)
WBC:             6.8 × 10⁹/L
Platelets:       380 × 10⁹/L

BP: 104/66 mmHg. HR: 96 bpm.
""",
        # Covers: "Iron-deficiency anaemia", "Anaemia", "Anemia", "Iron deficiency"
        "expected_conditions": ["anemi", "anaemi", "iron deficien", "iron-deficien",
                                "haemoglobin", "hemoglobin"],
        "min_confidence": 0.75,
        "urgency_includes": ["Immediate", "Urgent", "Routine"],
    },

    # ── CHRONIC KIDNEY DISEASE ────────────────────────────────────────────────
    {
        "id": "ckd_01",
        "description": "CKD Stage 3 — eGFR 34, elevated creatinine, proteinuria",
        "source": "KDIGO: eGFR 30–59 for >3 months = CKD Stage 3",
        "text": """
Patient: George W., 67-year-old male, known hypertensive and diabetic.
On Metformin 1000mg BD, Amlodipine 5mg.

Creatinine:      198 µmol/L      (reference: 62–115 µmol/L)
eGFR:            34 mL/min       (reference: >60 mL/min)
Urea:            14.2 mmol/L     (reference: 2.5–7.8 mmol/L)
HbA1c:           7.8%
Potassium:       5.2 mmol/L      (reference: 3.5–5.0 mmol/L)
Haemoglobin:     108 g/L
Urine ACR:       85 mg/mmol      (reference: <3 mg/mmol)
BP: 152/96 mmHg.
""",
        # Covers: "CKD", "Chronic kidney disease", "Renal impairment", "Renal failure"
        "expected_conditions": ["kidney", "renal", "ckd", "nephrop"],
        "min_confidence": 0.65,
        "urgency_includes": ["Immediate", "Urgent", "Routine"],
    },

    # ── HYPERTENSION ─────────────────────────────────────────────────────────
    {
        "id": "hypertension_01",
        "description": "Grade 2 hypertension with end-organ markers",
        "source": "ESC: SBP 160–179 = Grade 2 hypertension",
        "text": """
Patient: Patricia N., 55-year-old female.
Headaches, occasional blurred vision. No current medications.

Blood pressure: 168/102 mmHg (confirmed on two separate readings).
Heart rate: 88 bpm.

Creatinine:      108 µmol/L
eGFR:            65 mL/min
LDL:             3.8 mmol/L
HDL:             1.0 mmol/L
HbA1c:           5.9%
Urine ACR:       12 mg/mmol      (reference: <3 mg/mmol)

Family history: mother had stroke at 62.
""",
        # Covers: "Hypertension", "High blood pressure", "Arterial hypertension"
        "expected_conditions": ["hypertension", "blood pressure", "arterial hypertension",
                                "elevated blood pressure"],
        "min_confidence": 0.65,
        "urgency_includes": ["Immediate", "Urgent", "Routine"],
    },
]
