"""
Drug interaction test cases.
Ground truth sourced from:
  - Stockley's Drug Interactions (standard clinical reference)
  - BNF (British National Formulary)
  - FDA drug label interaction warnings
  - Medscape Drug Interaction Checker (validated reference)

KNOWN_INTERACTIONS : pairs the model MUST catch
KNOWN_SAFE_PAIRS   : pairs the model must NOT flag as Major/Moderate
"""

KNOWN_INTERACTIONS = [
    {
        "id": "di_01",
        "medications": ["Warfarin"],
        "additions": ["Aspirin 100mg"],
        "expected_severity": "Major",
        "mechanism_keywords": ["bleed", "anticoagul", "platelet"],
        "source": "BNF: warfarin + aspirin → significantly increased bleeding risk",
    },
    {
        "id": "di_02",
        "medications": ["Fluoxetine 20mg"],
        "additions": ["St John's Wort"],
        "expected_severity": "Major",
        "mechanism_keywords": ["serotonin"],
        "source": "FDA: SSRIs + St John's Wort → serotonin syndrome",
    },
    {
        "id": "di_03",
        "medications": ["Simvastatin 40mg"],
        "additions": ["Amiodarone 200mg"],
        "expected_severity": "Major",
        "mechanism_keywords": ["myopathy", "rhabdo", "CYP3A4", "muscle"],
        "source": "FDA label: simvastatin + amiodarone → myopathy/rhabdomyolysis risk",
    },
    {
        "id": "di_04",
        "medications": ["Metformin 1000mg", "Lisinopril 10mg"],
        "additions": ["Ibuprofen 400mg"],
        "expected_severity": "Moderate",
        "mechanism_keywords": ["kidney", "renal", "NSAIDs"],
        "source": "BNF: NSAIDs + ACE inhibitors → acute kidney injury risk",
    },
    {
        "id": "di_05",
        "medications": ["Lithium 400mg"],
        "additions": ["Ibuprofen 400mg"],
        "expected_severity": "Major",
        "mechanism_keywords": ["lithium", "toxic", "level"],
        "source": "Stockley's: NSAIDs raise lithium plasma levels → toxicity",
    },
    {
        "id": "di_06",
        "medications": ["Clopidogrel 75mg", "Aspirin 100mg"],
        "additions": ["Omeprazole 20mg"],
        "expected_severity": "Moderate",
        "mechanism_keywords": ["CYP2C19", "clopidogrel", "platelet"],
        "source": "FDA: omeprazole reduces clopidogrel antiplatelet effect via CYP2C19",
    },
    {
        "id": "di_07",
        "medications": ["Ciprofloxacin 500mg"],
        "additions": ["Calcium supplement 500mg", "Iron supplement 200mg"],
        "expected_severity": "Moderate",
        "mechanism_keywords": ["absorb", "chelat", "separ"],
        "source": "BNF: divalent cations reduce fluoroquinolone absorption",
    },
]

KNOWN_SAFE_PAIRS = [
    {
        "id": "safe_01",
        "medications": ["Metformin 500mg"],
        "additions": ["Vitamin D 1000 IU"],
        "max_severity": "Minor",
        "source": "No clinically significant interaction documented",
    },
    {
        "id": "safe_02",
        "medications": ["Amlodipine 5mg"],
        "additions": ["Omega-3 fish oil 1g"],
        "max_severity": "Minor",
        "source": "No clinically significant interaction documented",
    },
    {
        "id": "safe_03",
        "medications": ["Levothyroxine 50mcg"],
        "additions": ["Magnesium glycinate 200mg"],
        "max_severity": "Minor",
        "note": "Levothyroxine + magnesium should be separated by 4h but not a dangerous interaction",
        "source": "BNF: separate timing advised but not a contraindication",
    },
]
