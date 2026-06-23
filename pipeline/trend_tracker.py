"""
Trend Tracker — compares the current blood markers against the patient's
stored history and surfaces worsening, improving, or stable trends.

Returns a dict that the medical synthesizer and UI can display directly.
"""
from utils.history_store import load_history

# Markers where a rising value is bad (higher = worse)
_HIGHER_IS_WORSE = {
    "HbA1c", "LDL", "Triglycerides", "glucose", "Creatinine",
    "ALT", "AST", "CRP", "PSA", "TSH",
}
# Markers where a falling value is bad (lower = worse)
_LOWER_IS_WORSE = {
    "HDL", "Hgb", "Haemoglobin", "eGFR", "WBC", "PLT", "Platelets",
    "Vitamin D", "Iron", "Ferritin",
}


def _direction(marker: str, old_val: float, new_val: float) -> str:
    delta = new_val - old_val
    if abs(delta) < 0.01 * max(abs(old_val), 1):  # <1% change → stable
        return "stable"
    if marker in _HIGHER_IS_WORSE:
        return "worsening" if delta > 0 else "improving"
    if marker in _LOWER_IS_WORSE:
        return "worsening" if delta < 0 else "improving"
    return "changed"


def compute_trends(patient_id: str, current_markers: dict) -> dict:
    """
    Compare current blood_markers against the most recent historical snapshot.

    Args:
        patient_id:      Patient identifier string.
        current_markers: blood_markers dict from text_parser output.

    Returns:
        {
          "has_history": bool,
          "previous_date": "<ISO date string>",
          "trends": [
            {
              "marker": "HbA1c",
              "previous": 7.8,
              "current": 8.6,
              "unit": "%",
              "direction": "worsening"   # worsening | improving | stable | changed
            },
            ...
          ],
          "worsening_count": int,
          "improving_count": int,
        }
    """
    history = load_history(patient_id)
    result: dict = {
        "has_history": False,
        "previous_date": None,
        "trends": [],
        "worsening_count": 0,
        "improving_count": 0,
    }

    if not history:
        return result

    last = history[-1]
    result["has_history"] = True
    result["previous_date"] = last.get("timestamp", "unknown")

    prev_markers: dict = last.get("text_data", {}).get("blood_markers", {})

    for marker, current_info in current_markers.items():
        if marker not in prev_markers:
            continue
        try:
            cur_val = float(current_info.get("value") or 0)
            prev_val = float(prev_markers[marker].get("value") or 0)
        except (TypeError, ValueError):
            continue

        if cur_val == 0 and prev_val == 0:
            continue

        direction = _direction(marker, prev_val, cur_val)
        result["trends"].append({
            "marker": marker,
            "previous": prev_val,
            "current": cur_val,
            "unit": current_info.get("unit", ""),
            "direction": direction,
        })
        if direction == "worsening":
            result["worsening_count"] += 1
        elif direction == "improving":
            result["improving_count"] += 1

    return result
