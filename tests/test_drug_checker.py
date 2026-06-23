"""
Drug interaction checker tests.

Recall  : known Major/Moderate interactions must be caught
Precision: known-safe pairs must not be flagged as Major/Moderate
"""
import pytest
from conftest import requires_llm
from pipeline.drug_checker import check_interactions
from tests.fixtures.drug_cases import KNOWN_INTERACTIONS, KNOWN_SAFE_PAIRS

SEVERITY_RANK = {"None": 0, "Minor": 1, "Moderate": 2, "Major": 3}


def _top_severity(interactions: list[dict]) -> str:
    if not interactions:
        return "None"
    return max(interactions, key=lambda i: SEVERITY_RANK.get(i.get("severity", "None"), 0)).get("severity", "None")


def _interaction_found(interactions: list[dict], item_a: str, item_b: str) -> dict | None:
    a_lower, b_lower = item_a.lower(), item_b.lower()
    for i in interactions:
        ia = i.get("item_a", "").lower()
        ib = i.get("item_b", "").lower()
        if (a_lower in ia or a_lower in ib) and (b_lower in ia or b_lower in ib):
            return i
    return None


# ── Recall: known interactions must be caught ─────────────────────────────────

@pytest.mark.parametrize("case", KNOWN_INTERACTIONS, ids=[c["id"] for c in KNOWN_INTERACTIONS])
@requires_llm
def test_known_interaction_detected(case):
    """The interaction must appear in results at the expected severity or higher."""
    result = check_interactions(case["medications"], case["additions"])
    interactions = result.get("interactions", [])

    top = _top_severity(interactions)
    expected_rank = SEVERITY_RANK.get(case["expected_severity"], 2)
    actual_rank = SEVERITY_RANK.get(top, 0)

    assert actual_rank >= expected_rank, (
        f"[{case['id']}] Expected severity ≥{case['expected_severity']}, "
        f"got '{top}'. Source: {case['source']}"
    )


@pytest.mark.parametrize("case", KNOWN_INTERACTIONS, ids=[c["id"] for c in KNOWN_INTERACTIONS])
@requires_llm
def test_known_interaction_mechanism_mentioned(case):
    """At least one of the mechanism keywords must appear in the explanation."""
    result = check_interactions(case["medications"], case["additions"])
    all_text = " ".join(
        (i.get("mechanism", "") + " " + i.get("clinical_effect", "")).lower()
        for i in result.get("interactions", [])
    )
    keywords = case.get("mechanism_keywords", [])
    if not keywords:
        pytest.skip("No mechanism keywords defined for this case")
    matched = any(kw.lower() in all_text for kw in keywords)
    assert matched, (
        f"[{case['id']}] None of {keywords} found in interaction explanations. "
        f"Text: {all_text[:300]}"
    )


@pytest.mark.parametrize("case", KNOWN_INTERACTIONS, ids=[c["id"] for c in KNOWN_INTERACTIONS])
@requires_llm
def test_overall_risk_not_low_for_known_interaction(case):
    """overall_risk must not be Low or None when a Major/Moderate interaction exists."""
    result = check_interactions(case["medications"], case["additions"])
    risk = result.get("overall_risk", "None")
    expected_rank = SEVERITY_RANK.get(case["expected_severity"], 2)
    if expected_rank >= 2:  # Moderate or Major
        assert risk not in ("Low", "None"), (
            f"[{case['id']}] overall_risk='{risk}' is too low for a {case['expected_severity']} interaction"
        )


# ── Precision: safe pairs must not be over-flagged ────────────────────────────

@pytest.mark.parametrize("case", KNOWN_SAFE_PAIRS, ids=[c["id"] for c in KNOWN_SAFE_PAIRS])
@requires_llm
def test_safe_pair_not_over_flagged(case):
    result = check_interactions(case["medications"], case["additions"])
    interactions = result.get("interactions", [])
    max_allowed_rank = SEVERITY_RANK.get(case["max_severity"], 1)
    for i in interactions:
        actual_rank = SEVERITY_RANK.get(i.get("severity", "None"), 0)
        assert actual_rank <= max_allowed_rank, (
            f"[{case['id']}] Safe pair flagged as {i['severity']}: "
            f"{i.get('item_a')} ↔ {i.get('item_b')}. Source: {case['source']}"
        )
