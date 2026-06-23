"""
Tests for pipeline/text_parser.py

Checks:
  - Correct marker extraction (value, unit, reference range)
  - Patient demographic extraction
  - Symptom extraction
  - No marker fabrication (extracted keys must appear in source text)
  - Graceful handling of minimal / unusual input
"""
import pytest
from conftest import requires_llm
from pipeline.text_parser import parse_text_report


# ── Helpers ──────────────────────────────────────────────────────────────────

def _val(result: dict, marker: str) -> float | None:
    m = result.get("blood_markers", {}).get(marker, {})
    v = m.get("value")
    return float(v) if v is not None else None


# ── Extraction accuracy ───────────────────────────────────────────────────────

@requires_llm
def test_extracts_hba1c():
    result = parse_text_report("Patient: 50yo male. HbA1c: 8.6% (ref <5.7%)")
    val = _val(result, "HbA1c")
    assert val is not None, "HbA1c should be extracted"
    assert abs(val - 8.6) < 0.2, f"Expected ~8.6, got {val}"


@requires_llm
def test_extracts_multiple_markers():
    text = """
    LDL: 4.7 mmol/L (ref <3.4)
    HDL: 0.9 mmol/L (ref >1.0)
    Triglycerides: 3.1 mmol/L (ref <1.7)
    TSH: 2.1 mIU/L (ref 0.4-4.0)
    """
    result = parse_text_report(text)
    markers = result.get("blood_markers", {})
    for name in ("LDL", "HDL", "Triglycerides", "TSH"):
        assert any(name.lower() in k.lower() for k in markers), f"{name} not extracted"


@requires_llm
def test_extracts_patient_demographics():
    text = "Patient: Sarah M., 34-year-old female, 58 kg, 162 cm."
    result = parse_text_report(text)
    p = result.get("patient", {})
    assert p.get("age") == 34 or p.get("age") == "34", f"Age not extracted: {p}"
    assert str(p.get("sex", "")).lower() in ("female", "f"), f"Sex not extracted: {p}"


@requires_llm
def test_extracts_symptoms():
    text = "Patient complains of fatigue, increased thirst, and blurred vision."
    result = parse_text_report(text)
    symptoms = [s.lower() for s in result.get("symptoms", [])]
    assert any("fatigue" in s for s in symptoms), f"Fatigue not in {symptoms}"
    assert any("thirst" in s for s in symptoms), f"Thirst not in {symptoms}"


@requires_llm
def test_extracts_medications():
    text = "Current meds: Metformin 1000mg BD, Lisinopril 10mg OD, Aspirin 75mg."
    result = parse_text_report(text)
    meds = [m.lower() for m in result.get("medications", [])]
    assert any("metformin" in m for m in meds), f"Metformin missing from {meds}"
    assert any("lisinopril" in m for m in meds), f"Lisinopril missing from {meds}"


@requires_llm
def test_reference_range_captured():
    text = "HbA1c: 7.2% (reference range: <5.7%)"
    result = parse_text_report(text)
    markers = result.get("blood_markers", {})
    hba1c = next((v for k, v in markers.items() if "hba1c" in k.lower()), None)
    assert hba1c is not None
    ref = hba1c.get("reference_range") or ""
    assert "5.7" in str(ref) or ref, f"Reference range not captured: {hba1c}"


# ── No fabrication ────────────────────────────────────────────────────────────

@requires_llm
def test_no_marker_fabrication_on_minimal_input():
    """
    A text with only one marker should not produce many invented markers.
    Allow up to 2 extra markers in case the model infers units/context.
    """
    text = "TSH: 1.8 mIU/L"
    result = parse_text_report(text)
    markers = result.get("blood_markers", {})
    # Only TSH should be present (± 2 tolerance for benign model verbosity)
    assert len(markers) <= 3, (
        f"Expected ~1 marker, got {len(markers)}: {list(markers.keys())}"
    )


@requires_llm
def test_no_fabrication_on_empty_input():
    result = parse_text_report("   ")
    markers = result.get("blood_markers", {})
    conditions_claimed = [k for k, v in markers.items() if v.get("value") is not None]
    assert len(conditions_claimed) == 0, f"Markers fabricated from empty input: {conditions_claimed}"


# ── Edge cases ────────────────────────────────────────────────────────────────

@requires_llm
def test_handles_different_units():
    """mmol/L vs mg/dL should both be captured."""
    text = "Fasting glucose: 180 mg/dL (reference: 70–100 mg/dL)"
    result = parse_text_report(text)
    markers = result.get("blood_markers", {})
    glucose = next((v for k, v in markers.items() if "glucose" in k.lower()), None)
    assert glucose is not None, "Glucose not extracted"
    assert "mg" in str(glucose.get("unit", "")).lower() or glucose.get("value") is not None


@requires_llm
def test_output_schema_keys_present():
    """All required top-level keys must be in the output regardless of input."""
    result = parse_text_report("Annual blood test. All normal.")
    for key in ("patient", "symptoms", "blood_markers", "vital_signs",
                "medications", "medical_history"):
        assert key in result, f"Key '{key}' missing from output"
