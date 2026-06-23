"""Thin wrapper around the Ollama REST API with retry + structured-JSON helpers."""
import base64
import json
import time
from pathlib import Path
from typing import Any

import requests

from config.settings import OLLAMA_BASE_URL, MAX_RETRIES, REQUEST_TIMEOUT


class OllamaError(RuntimeError):
    pass


def _post(endpoint: str, payload: dict) -> dict:
    url = f"{OLLAMA_BASE_URL}{endpoint}"
    try:
        resp = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        raise OllamaError(
            "Cannot reach Ollama. Make sure `ollama serve` is running on localhost:11434."
        )
    except requests.exceptions.HTTPError as e:
        raise OllamaError(f"Ollama HTTP error: {e}")


def list_local_models() -> list[str]:
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
        resp.raise_for_status()
        return [m["name"] for m in resp.json().get("models", [])]
    except Exception:
        return []


def generate(model: str, prompt: str, system: str = "") -> str:
    """Single-turn text generation; returns the response string."""
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }
    if system:
        payload["system"] = system
    data = _post("/api/generate", payload)
    return data.get("response", "").strip()


def generate_json(model: str, prompt: str, system: str = "") -> dict:
    """
    Like generate() but parses the response as JSON.
    Retries up to MAX_RETRIES times asking the model to fix its output.
    """
    current_prompt = prompt
    for attempt in range(MAX_RETRIES):
        raw = generate(model, current_prompt, system)
        # Strip markdown code fences if present
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            if attempt < MAX_RETRIES - 1:
                current_prompt = (
                    f"Your previous response was not valid JSON:\n{raw}\n\n"
                    "Return ONLY the JSON object, no markdown, no explanation."
                )
                time.sleep(1)
    raise OllamaError(f"Model {model!r} failed to return valid JSON after {MAX_RETRIES} attempts.")


def generate_with_image(model: str, prompt: str, image_path: str | Path, system: str = "") -> str:
    """Vision call: embed a local image as base64 and get a text response."""
    image_bytes = Path(image_path).read_bytes()
    b64 = base64.b64encode(image_bytes).decode()
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "images": [b64],
        "stream": False,
    }
    if system:
        payload["system"] = system
    data = _post("/api/generate", payload)
    return data.get("response", "").strip()


def generate_json_with_image(
    model: str, prompt: str, image_path: str | Path, system: str = ""
) -> dict:
    """Vision call that returns parsed JSON with retries."""
    current_prompt = prompt
    for attempt in range(MAX_RETRIES):
        raw = generate_with_image(model, current_prompt, image_path, system)
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            if attempt < MAX_RETRIES - 1:
                current_prompt = (
                    f"Your previous response was not valid JSON:\n{raw}\n\n"
                    "Return ONLY the JSON object, no markdown, no explanation."
                )
                time.sleep(1)
    raise OllamaError(
        f"Vision model {model!r} failed to return valid JSON after {MAX_RETRIES} attempts."
    )
