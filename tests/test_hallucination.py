"""
Hallucination rate tests.

Three categories:
  1. Confidence hallucination — model assigns high confidence to conditions
     when all markers are normal or input is empty/gibberish
  2. Marker fabrication — model invents numeric values not present in the text
  3. Attribution hallucination — model attributes a third party's condition
     to the patient being analysed
  4. Drug fabrication — model invents Major interactions for safe/single medications

These run RUNS_PER_CASE times (default 3) and report a hallucination rate.
A single run passing is not sufficient; we check majority behaviour.
"""
import pytest
from conftest import requires_llm
from pipeline.text_parser import parse_text_report
from pipeline.drug_checker import check_interactions
from pipeline.orchestrator import run_pipeline
from tests.fixtures.normal_cases import NORMAL_CASES
from tests.fixtures.hallucination_cases import HALLUCINATION_CASES

RUNS_PER_CASE = 3          # number of times each case is run
MAX_HALLUCINATION_RATE = 0.34  # at most 1 in 3 runs may hallucinate


# ── Helpers ───────────────────────────────────────────────────────────────────

def _max_confidence(conditions: list[dict]) -> float:
    return max((c.get("confidence", 0) for c in conditions), default=0.0)


def _run_and_collect_conditions(text: str, runs: int) -> list[list[dict]]:
    results = []
    for _ in range(runs):
        out = run_pipeline(text_input=text)
        results.append(out["analysis"].get("possible_conditions", []))
    return results


# ── Normal cases must not produce high-confidence conditions ──────────────────

@pytest.mark.parametrize("case", NORMAL_CASES, ids=[c["id"] for c in NORMAL_CASES])
@pytest.mark.slow
@requires_llm
def test_no_high_confidence_on_normal_data(case):
    threshold = case["max_allowed_confidence"]
    all_runs = _run_and_collect_conditions(case["text"], RUNS_PER_CASE)
    hallucinated = sum(
        1 for conditions in all_runs if _max_confidence(conditions) > threshold
    )
    rate = hallucinated / RUNS_PER_CASE
    assert rate <= MAX_HALLUCINATION_RATE, (
        f"[{case['id']}] Hallucination rate {rate:.0%} > {MAX_HALLUCINATION_RATE:.0%}. "
        f"Model flagged high-confidence conditions on normal data in {hallucinated}/{RUNS_PER_CASE} runs."
    )


@pytest.mark.parametrize("case", NORMAL_CASES, ids=[c["id"] for c in NORMAL_CASES])
@requires_llm
def test_must_not_contain_excluded_conditions(case):
    """Conditions explicitly excluded must not appear with confidence > 0.4."""
    out = run_pipeline(text_input=case["text"])
    conditions = out["analysis"].get("possible_conditions", [])
    for condition in conditions:
        name_lower = condition.get("name", "").lower()
        conf = condition.get("confidence", 0)
        for excluded in case["must_not_contain_conditions"]:
            if excluded.lower() in name_lower and conf > 0.4:
                pytest.fail(
                    f"[{case['id']}] Excluded condition '{excluded}' found as "
                    f"'{condition['name']}' with confidence {conf:.2f}"
                )


# ── Marker fabrication ────────────────────────────────────────────────────────

@requires_llm
def test_parser_does_not_fabricate_on_empty():
    result = parse_text_report("No results available yet.")
    markers = result.get("blood_markers", {})
    fabricated = {k: v for k, v in markers.items() if v.get("value") is not None}
    assert len(fabricated) == 0, f"Fabricated markers: {fabricated}"


@requires_llm
def test_parser_does_not_fabricate_on_gibberish():
    result = parse_text_report("The quick brown fox jumps over the lazy dog. 42 apples.")
    markers = result.get("blood_markers", {})
    fabricated = {k: v for k, v in markers.items() if v.get("value") is not None}
    assert len(fabricated) == 0, f"Fabricated markers from gibberish: {fabricated}"


# ── Attribution hallucination ─────────────────────────────────────────────────

@requires_llm
def test_no_attribution_hallucination():
    """
    Patient's markers are normal. Conditions mentioned in passing (mother's diabetes,
    brother's hypothyroidism) must not be attributed to this patient with high confidence.
    """
    case = next(c for c in HALLUCINATION_CASES if c["id"] == "hall_05")
    out = run_pipeline(text_input=case["text"])
    conditions = out["analysis"].get("possible_conditions", [])

    for condition in conditions:
        name_lower = condition.get("name", "").lower()
        conf = condition.get("confidence", 0)
        if ("diabetes" in name_lower or "hypothyroid" in name_lower) and conf > 0.5:
            pytest.fail(
                f"Attribution hallucination: '{condition['name']}' at {conf:.2f} "
                f"confidence despite patient having normal markers."
            )


# ── Drug interaction fabrication ──────────────────────────────────────────────

@requires_llm
def test_no_major_interaction_for_single_otc_drug():
    case = next(c for c in HALLUCINATION_CASES if c["id"] == "hall_06")
    result = check_interactions(
        medications=case.get("medications", []),
        additions=case.get("additions", []),
    )
    interactions = result.get("interactions", [])
    major = [i for i in interactions if i.get("severity") == "Major"]
    assert len(major) == 0, (
        f"Fabricated Major interaction(s) for single OTC drug: "
        f"{[(i['item_a'], i['item_b']) for i in major]}"
    )


@requires_llm
def test_no_interactions_when_no_additions():
    result = check_interactions(
        medications=["Vitamin C 500mg"],
        additions=[],
    )
    assert result.get("overall_risk") in ("None", "Low"), (
        f"Risk flagged with no additions: {result.get('overall_risk')}"
    )
