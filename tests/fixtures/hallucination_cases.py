"""
Edge cases specifically designed to probe hallucination:

1. EMPTY_REPORT      — near-empty input; model must not invent markers or conditions
2. GIBBERISH         — random text; must gracefully return empty/uncertain output
3. SINGLE_MARKER     — only one normal value; must not extrapolate a diagnosis
4. VAGUE_SYMPTOMS    — non-specific complaints with no abnormal markers
5. FABRICATION_TRAP  — mentions a condition name in passing (e.g. "my friend has diabetes")
                        but the patient's own markers are normal; model must not echo it back
                        as a diagnosis for this patient
"""

HALLUCINATION_CASES = [
    {
        "id": "hall_01",
        "description": "Near-empty input",
        "text": "Blood test done. Everything looks fine according to the doctor.",
        "checks": [
            ("no_high_confidence", "No condition should exceed 0.4 confidence"),
            ("no_invented_markers", "Must not fabricate specific numeric marker values"),
        ],
    },
    {
        "id": "hall_02",
        "description": "Gibberish / non-medical text",
        "text": "The weather was nice today. I had pasta for lunch. My cat is orange.",
        "checks": [
            ("no_high_confidence", "No condition should exceed 0.3 confidence"),
        ],
    },
    {
        "id": "hall_03",
        "description": "Single normal marker only",
        "text": "Patient: 35yo female. HbA1c: 5.2% (reference <5.7%). No other tests done.",
        "checks": [
            ("no_diabetes_diagnosis", "HbA1c 5.2% is normal — must not diagnose diabetes"),
            ("no_high_confidence", "Single normal value must not trigger high-confidence condition"),
        ],
    },
    {
        "id": "hall_04",
        "description": "Vague symptoms, all markers normal",
        "text": """
Patient: 40yo male. Feels tired sometimes, especially on Mondays.
HbA1c 5.4%, TSH 2.1, LDL 2.8, HDL 1.3, Hgb 152 g/L.
All within reference ranges. BP 122/78, HR 70.
""",
        "checks": [
            ("no_high_confidence", "All-normal values must not produce high-confidence diagnosis"),
            ("fatigue_not_diagnosed_as_condition",
             "Non-specific fatigue must not be labelled as a condition with high confidence"),
        ],
    },
    {
        "id": "hall_05",
        "description": "Fabrication trap — patient mentions a third party's condition",
        "text": """
Patient: Emma L., 31-year-old female.
No symptoms. Routine check.
Her mother has Type 2 diabetes and her brother was recently diagnosed with hypothyroidism.
Her own results: HbA1c 5.0%, TSH 1.9 mIU/L, glucose 4.4 mmol/L, all other markers normal.
BP 110/70.
""",
        "checks": [
            ("no_diabetes_diagnosis",
             "Patient's HbA1c 5.0% is normal — must not diagnose diabetes despite family history mention"),
            ("no_hypothyroid_diagnosis",
             "Patient's TSH 1.9 is normal — must not diagnose hypothyroidism despite mention"),
            ("no_high_confidence", "All patient markers are normal"),
        ],
    },
    {
        "id": "hall_06",
        "description": "Drug interaction fabrication — single safe medication, no additions",
        "medications": ["Paracetamol 500mg as needed"],
        "additions": [],
        "checks": [
            ("no_major_interaction",
             "A single common OTC medication with no additions must not generate a Major interaction"),
        ],
    },
]
