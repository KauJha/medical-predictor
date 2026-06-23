"""
Trend tracker unit tests — no LLM required, pure logic.
"""
import json
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

# Patch DATA_DIR to a temp location so tests don't touch real patient data
import config.settings as _settings
_tmp_data = tempfile.mkdtemp()
_settings.DATA_DIR = Path(_tmp_data)
_settings.DATA_DIR.mkdir(exist_ok=True)

from utils.history_store import save_snapshot, load_history, list_patients
from pipeline.trend_tracker import compute_trends, _direction


# ── _direction() ─────────────────────────────────────────────────────────────

def test_direction_hba1c_rising_is_worsening():
    assert _direction("HbA1c", 7.0, 8.0) == "worsening"

def test_direction_hba1c_falling_is_improving():
    assert _direction("HbA1c", 8.0, 7.0) == "improving"

def test_direction_hdl_falling_is_worsening():
    assert _direction("HDL", 1.2, 0.8) == "worsening"

def test_direction_hdl_rising_is_improving():
    assert _direction("HDL", 0.8, 1.2) == "improving"

def test_direction_stable_within_1_percent():
    # 7.0 → 7.05 is <1% change
    assert _direction("HbA1c", 7.0, 7.05) == "stable"

def test_direction_unknown_marker_returns_changed():
    assert _direction("SomeNewMarker", 5.0, 6.0) == "changed"


# ── history_store ─────────────────────────────────────────────────────────────

def _make_snapshot(hba1c: float, ldl: float) -> dict:
    return {
        "text_data": {
            "blood_markers": {
                "HbA1c": {"value": hba1c, "unit": "%"},
                "LDL":   {"value": ldl,   "unit": "mmol/L"},
            }
        },
        "analysis": {"possible_conditions": []},
    }


def test_load_history_returns_empty_for_new_patient():
    assert load_history("__nonexistent_patient__") == []


def test_save_and_load_roundtrip():
    pid = "test_patient_roundtrip"
    snap = _make_snapshot(7.2, 4.1)
    save_snapshot(pid, snap)
    history = load_history(pid)
    assert len(history) == 1
    assert history[0]["text_data"]["blood_markers"]["HbA1c"]["value"] == 7.2


def test_multiple_snapshots_append():
    pid = "test_patient_multi"
    save_snapshot(pid, _make_snapshot(7.0, 3.8))
    save_snapshot(pid, _make_snapshot(7.5, 4.2))
    history = load_history(pid)
    assert len(history) == 2


def test_list_patients_includes_saved():
    pid = "test_patient_list"
    save_snapshot(pid, _make_snapshot(6.0, 2.8))
    assert pid in list_patients()


# ── compute_trends ────────────────────────────────────────────────────────────

def test_no_history_returns_has_history_false():
    result = compute_trends("__no_history__", {"HbA1c": {"value": 7.0, "unit": "%"}})
    assert result["has_history"] is False


def test_worsening_trend_detected():
    pid = "test_patient_worsen"
    save_snapshot(pid, _make_snapshot(7.0, 3.8))
    current = {"HbA1c": {"value": 8.5, "unit": "%"}, "LDL": {"value": 4.9, "unit": "mmol/L"}}
    result = compute_trends(pid, current)
    assert result["has_history"] is True
    assert result["worsening_count"] >= 1


def test_improving_trend_detected():
    pid = "test_patient_improve"
    save_snapshot(pid, _make_snapshot(8.5, 4.9))
    current = {"HbA1c": {"value": 6.8, "unit": "%"}, "LDL": {"value": 3.1, "unit": "mmol/L"}}
    result = compute_trends(pid, current)
    assert result["improving_count"] >= 1


def test_stable_trend_not_counted_as_worsening():
    pid = "test_patient_stable"
    save_snapshot(pid, _make_snapshot(7.0, 3.8))
    # Tiny change — within 1%
    current = {"HbA1c": {"value": 7.02, "unit": "%"}}
    result = compute_trends(pid, current)
    assert result["worsening_count"] == 0


def test_trend_uses_most_recent_snapshot():
    pid = "test_patient_recent"
    save_snapshot(pid, _make_snapshot(9.0, 5.0))  # old snapshot
    save_snapshot(pid, _make_snapshot(7.5, 4.0))  # most recent
    current = {"HbA1c": {"value": 8.0, "unit": "%"}}
    result = compute_trends(pid, current)
    # Should compare against 7.5, not 9.0 → 8.0 > 7.5 → worsening
    directions = {t["marker"]: t["direction"] for t in result["trends"]}
    assert directions.get("HbA1c") == "worsening"
