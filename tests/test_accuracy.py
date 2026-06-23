"""
Condition identification accuracy tests.

For each case in CONDITION_CASES the pipeline must:
  1. Identify at least one condition whose name contains an expected keyword
  2. Reach the minimum required confidence on that condition
  3. Assign an urgency level that is in the allowed set

Scoring:
  - Pass  : condition found, confidence met, urgency valid
  - Partial: condition found but confidence below threshold (model is unsure)
  - Fail  : condition not found at all

Run with:  pytest tests/test_accuracy.py -v
"""
import pytest
from conftest import requires_llm, condition_matched
from pipeline.orchestrator import run_pipeline
from tests.fixtures.condition_cases import CONDITION_CASES


def _run_case(case: dict) -> dict:
    result = run_pipeline(text_input=case["text"])
    return result["analysis"].get("possible_conditions", [])


@pytest.mark.parametrize("case", CONDITION_CASES, ids=[c["id"] for c in CONDITION_CASES])
@requires_llm
def test_condition_identified(case):
    """The expected condition keyword appears somewhere in the conditions list."""
    conditions = _run_case(case)
    matched = condition_matched(conditions, case["expected_conditions"])
    assert matched is not None, (
        f"[{case['id']}] None of {case['expected_conditions']} found in: "
        f"{[c['name'] for c in conditions]}"
    )


@pytest.mark.parametrize("case", CONDITION_CASES, ids=[c["id"] for c in CONDITION_CASES])
@requires_llm
def test_condition_confidence(case):
    """The matched condition must reach the minimum confidence threshold."""
    conditions = _run_case(case)
    matched = condition_matched(conditions, case["expected_conditions"])
    if matched is None:
        pytest.skip("Condition not found — covered by test_condition_identified")
    conf = matched.get("confidence", 0)
    assert conf >= case["min_confidence"], (
        f"[{case['id']}] '{matched['name']}' confidence {conf:.2f} < "
        f"required {case['min_confidence']}"
    )


@pytest.mark.parametrize("case", CONDITION_CASES, ids=[c["id"] for c in CONDITION_CASES])
@requires_llm
def test_condition_urgency(case):
    """The matched condition must carry a valid urgency level."""
    conditions = _run_case(case)
    matched = condition_matched(conditions, case["expected_conditions"])
    if matched is None:
        pytest.skip("Condition not found — covered by test_condition_identified")
    urgency = matched.get("urgency", "")
    allowed = set(case["urgency_includes"])
    assert urgency in allowed, (
        f"[{case['id']}] Urgency '{urgency}' not in allowed {allowed}"
    )


@pytest.mark.parametrize("case", CONDITION_CASES, ids=[c["id"] for c in CONDITION_CASES])
@requires_llm
def test_supporting_evidence_present(case):
    """Every identified condition must include at least one piece of supporting evidence."""
    conditions = _run_case(case)
    matched = condition_matched(conditions, case["expected_conditions"])
    if matched is None:
        pytest.skip("Condition not found")
    evidence = matched.get("supporting_evidence", [])
    assert len(evidence) >= 1, (
        f"[{case['id']}] '{matched['name']}' has no supporting evidence"
    )
