"""Thin wrapper around the Ollama REST API with retry + structured-JSON helpers."""
import base64
import json
import re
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


def _extract_json(raw: str) -> dict:
    """
    Best-effort extraction of a JSON object from a model response.

    Tries in order:
      1. Direct parse (model obeyed instructions perfectly)
      2. Strip markdown code fences (```json ... ``` or ``` ... ```)
      3. Find the first {...} block via regex (model added preamble/postamble)
    Raises json.JSONDecodeError if all attempts fail.
    """
    text = raw.strip()

    # 1. Direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 2. Strip code fences — handles ```json, ``` json, ``` , etc.
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if fence_match:
        try:
            return json.loads(fence_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 3. Extract the outermost {...} block
    brace_match = re.search(r"\{.*\}", text, re.DOTALL)
    if brace_match:
        try:
            return json.loads(brace_match.group(0))
        except json.JSONDecodeError:
            pass

    raise json.JSONDecodeError("No valid JSON object found", text, 0)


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
    Generate and parse a JSON response.

    Uses Ollama's format='json' constrained-decoding mode so the model is
    forced at the token level to emit valid JSON — virtually eliminating
    parse failures. Falls back to _extract_json() for any edge cases, with
    up to MAX_RETRIES attempts total.
    """
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",   # Ollama grammar-constrained JSON mode
    }
    if system:
        payload["system"] = system

    current_payload = payload.copy()
    last_raw = ""

    for attempt in range(MAX_RETRIES):
        data = _post("/api/generate", current_payload)
        last_raw = data.get("response", "").strip()
        try:
            return _extract_json(last_raw)
        except json.JSONDecodeError:
            if attempt < MAX_RETRIES - 1:
                # Ask the model to self-correct; keep format=json active
                current_payload["prompt"] = (
                    f"Your previous response was not a valid JSON object:\n{last_raw}\n\n"
                    "Return ONLY the JSON object with no extra text."
                )
                time.sleep(1)

    raise OllamaError(
        f"Model {model!r} failed to return valid JSON after {MAX_RETRIES} attempts.\n"
        f"Last response: {last_raw[:300]}"
    )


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
    """Vision call that returns parsed JSON. Uses format='json' + _extract_json fallback."""
    image_bytes = Path(image_path).read_bytes()
    b64 = base64.b64encode(image_bytes).decode()

    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "images": [b64],
        "stream": False,
        "format": "json",
    }
    if system:
        payload["system"] = system

    current_payload = payload.copy()
    last_raw = ""

    for attempt in range(MAX_RETRIES):
        data = _post("/api/generate", current_payload)
        last_raw = data.get("response", "").strip()
        try:
            return _extract_json(last_raw)
        except json.JSONDecodeError:
            if attempt < MAX_RETRIES - 1:
                current_payload["prompt"] = (
                    f"Your previous response was not a valid JSON object:\n{last_raw}\n\n"
                    "Return ONLY the JSON object with no extra text."
                )
                current_payload["images"] = [b64]
                time.sleep(1)

    raise OllamaError(
        f"Vision model {model!r} failed to return valid JSON after {MAX_RETRIES} attempts.\n"
        f"Last response: {last_raw[:300]}"
    )
