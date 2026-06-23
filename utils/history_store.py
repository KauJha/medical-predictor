"""
Per-patient history persistence.

Each patient gets a single JSON file: data/patients/<patient_id>.json
It holds an ordered list of analysis snapshots used by the trend tracker.
"""
import json
from datetime import datetime
from pathlib import Path

from config.settings import DATA_DIR


def _patient_path(patient_id: str) -> Path:
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in patient_id)
    return DATA_DIR / f"{safe}.json"


def load_history(patient_id: str) -> list[dict]:
    """Return all stored snapshots for this patient, oldest first."""
    path = _patient_path(patient_id)
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def save_snapshot(patient_id: str, pipeline_output: dict) -> None:
    """Append the current pipeline output to the patient's history file."""
    path = _patient_path(patient_id)
    history = load_history(patient_id)
    snapshot = {
        "timestamp": datetime.now().isoformat(),
        "text_data": pipeline_output.get("text_data", {}),
        "analysis": pipeline_output.get("analysis", {}),
    }
    history.append(snapshot)
    path.write_text(json.dumps(history, indent=2), encoding="utf-8")


def list_patients() -> list[str]:
    """Return all patient IDs that have stored history."""
    return [p.stem for p in DATA_DIR.glob("*.json")]
