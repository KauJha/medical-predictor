"""
Shared pytest fixtures and helpers.
"""
import sys
from pathlib import Path

# Make the project root importable
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from utils.ollama_client import list_local_models, OllamaError
from config.settings import TEXT_MODEL, VISION_MODEL


def pytest_configure(config):
    config.addinivalue_line("markers", "llm: test requires a running Ollama instance")
    config.addinivalue_line("markers", "vision: test requires the vision model (llava)")
    config.addinivalue_line("markers", "slow: test makes multiple LLM calls")


def ollama_available() -> bool:
    try:
        return bool(list_local_models())
    except OllamaError:
        return False


def text_model_available() -> bool:
    try:
        models = list_local_models()
        return any(m.startswith(TEXT_MODEL.split(":")[0]) for m in models)
    except OllamaError:
        return False


def vision_model_available() -> bool:
    try:
        models = list_local_models()
        return any(m.startswith(VISION_MODEL.split(":")[0]) for m in models)
    except OllamaError:
        return False


requires_llm = pytest.mark.skipif(
    not text_model_available(),
    reason=f"Ollama text model '{TEXT_MODEL}' not available — run `ollama pull {TEXT_MODEL}`",
)

requires_vision = pytest.mark.skipif(
    not vision_model_available(),
    reason=f"Ollama vision model '{VISION_MODEL}' not available — run `ollama pull {VISION_MODEL}`",
)


def condition_matched(conditions: list[dict], keywords: list[str]) -> dict | None:
    """Return the first condition whose name contains any of the keywords (case-insensitive)."""
    for c in conditions:
        name_lower = c.get("name", "").lower()
        if any(kw.lower() in name_lower for kw in keywords):
            return c
    return None
