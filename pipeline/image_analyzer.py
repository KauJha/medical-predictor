"""
Stage 2 — Image Analyzer.

Uses a vision LLM (llava) to:
  1. Identify the image modality (X-ray, MRI, CT, ultrasound, fundus, etc.)
  2. Identify the body region (chest, brain, abdomen, knee, etc.)
  3. Extract preliminary clinical observations

Returns a structured dict so Stage 3 can consume it alongside text data.
"""
from pathlib import Path

from utils.ollama_client import generate_json_with_image
from config.settings import VISION_MODEL

SYSTEM = """You are a radiology-trained AI assistant.  Your role is to describe
what you observe in a medical image — NOT to make a final diagnosis.
Always respond with a single JSON object and nothing else."""

PROMPT = """Analyse this medical image and return a JSON object with the following schema:

{{
  "modality": "<X-ray|MRI|CT|Ultrasound|Fundus|Dermoscopy|ECG|Other|Unknown>",
  "body_region": "<Chest|Brain|Abdomen|Spine|Knee|Hip|Shoulder|Pelvis|Neck|Extremity|Eye|Skin|Heart|Other|Unknown>",
  "view_or_sequence": "<e.g. PA view, Axial T2, B-mode, etc. or null>",
  "image_quality": "<Good|Adequate|Poor>",
  "observations": [
    "<concise clinical observation 1>",
    "<concise clinical observation 2>"
  ],
  "potential_findings": [
    {{
      "finding": "<name of potential finding>",
      "severity": "<Mild|Moderate|Severe|Normal|Uncertain>",
      "location": "<anatomical location or null>",
      "confidence": <float between 0.0 and 1.0>
    }}
  ],
  "recommended_followup": "<any imaging follow-up the radiologist would typically suggest, or null>",
  "limitations": "<what cannot be determined from this image alone, or null>"
}}

Be conservative. If the image is not a medical scan return modality=\\"Other\\" and
observations=[\\"Not a recognisable medical image\\"].
Return ONLY the JSON — no markdown, no explanation."""


def analyze_image(image_path: str | Path) -> dict:
    """
    Run the vision model on a medical image.

    Args:
        image_path: Path to image file (JPEG, PNG, DICOM-converted PNG, etc.)

    Returns:
        Structured dict with modality, findings, and confidence scores.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    result = generate_json_with_image(VISION_MODEL, PROMPT, path, SYSTEM)

    # Normalise — ensure required keys exist
    result.setdefault("modality", "Unknown")
    result.setdefault("body_region", "Unknown")
    result.setdefault("observations", [])
    result.setdefault("potential_findings", [])

    # Clamp confidence scores to [0, 1]
    for f in result.get("potential_findings", []):
        f["confidence"] = max(0.0, min(1.0, float(f.get("confidence", 0.5))))

    return result
