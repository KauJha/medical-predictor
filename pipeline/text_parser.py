"""
Stage 1 — Text Parser.

Accepts free-text input (blood report, symptom list, patient history, etc.)
and returns a structured dict of extracted medical values.
"""
from utils.ollama_client import generate_json
from config.settings import TEXT_MODEL

SYSTEM = """You are a medical data extraction assistant. Your only job is to read
unstructured clinical text and return a single JSON object.  You must NEVER
diagnose — only extract values. Use null for anything not mentioned."""

PROMPT_TEMPLATE = """Extract all medically relevant information from the text below
and return it as a JSON object with these top-level keys:

{{
  "patient": {{
    "age": <int|null>,
    "sex": "<male|female|other|null>",
    "weight_kg": <float|null>,
    "height_cm": <float|null>
  }},
  "symptoms": ["<symptom>", ...],
  "blood_markers": {{
    "<marker_name>": {{"value": <number|null>, "unit": "<string>", "reference_range": "<string|null>"}}
  }},
  "vital_signs": {{
    "blood_pressure_systolic": <int|null>,
    "blood_pressure_diastolic": <int|null>,
    "heart_rate_bpm": <int|null>,
    "temperature_c": <float|null>,
    "spo2_percent": <float|null>
  }},
  "medications": ["<name>", ...],
  "medical_history": ["<condition>", ...],
  "other_notes": "<any remaining relevant free text>"
}}

Rules:
- Marker names: use standard abbreviations (HbA1c, LDL, HDL, TSH, WBC, RBC, Hgb, PLT, etc.)
- Do NOT add keys that are not in the schema above
- Do NOT include any text outside the JSON object

INPUT TEXT:
{input_text}"""


def parse_text_report(raw_text: str) -> dict:
    """
    Parse a free-text medical report into structured data.

    Args:
        raw_text: Any medical text — blood report, symptom description, etc.

    Returns:
        Structured dict matching the schema above.
    """
    prompt = PROMPT_TEMPLATE.format(input_text=raw_text.strip())
    result = generate_json(TEXT_MODEL, prompt, SYSTEM)

    # Coerce null values — setdefault only fires on missing keys, not null ones
    for key in ("patient", "blood_markers", "vital_signs"):
        if not isinstance(result.get(key), dict):
            result[key] = {}
    for key in ("symptoms", "medications", "medical_history"):
        if not isinstance(result.get(key), list):
            result[key] = []
    if not isinstance(result.get("other_notes"), str):
        result["other_notes"] = ""

    # Coerce null values inside blood_markers entries
    for marker, info in (result.get("blood_markers") or {}).items():
        if not isinstance(info, dict):
            result["blood_markers"][marker] = {"value": None, "unit": "", "reference_range": None}

    return result
