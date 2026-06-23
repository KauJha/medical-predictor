"""
Stage 4 — Drug Interaction Checker.

Takes:
  - Current medications (from text_parser)
  - Suggested supplements / medical actions (from medical_analyzer)

Returns a structured list of interactions with severity ratings.
This runs as a safety gate AFTER the main analysis so its warnings
can be shown alongside the recommendations.
"""
import json

from utils.ollama_client import generate_json
from config.settings import TEXT_MODEL

SYSTEM = """You are a clinical pharmacist AI. Your only job is to identify
drug-drug and drug-supplement interactions from a provided list.
Be conservative: only flag interactions that are clinically documented.
Respond with a single JSON object and nothing else."""

PROMPT_TEMPLATE = """Check for clinically significant interactions between the
CURRENT MEDICATIONS and the SUGGESTED ADDITIONS listed below.

CURRENT MEDICATIONS:
{medications}

SUGGESTED ADDITIONS (supplements + new medical actions):
{additions}

Return a JSON object with this exact schema:
{{
  "interactions": [
    {{
      "item_a": "<drug or supplement name>",
      "item_b": "<drug or supplement name>",
      "severity": "<Major|Moderate|Minor|None>",
      "mechanism": "<brief explanation of why they interact>",
      "clinical_effect": "<what could happen to the patient>",
      "recommendation": "<what to do — avoid, monitor, separate timing, etc.>"
    }}
  ],
  "overall_risk": "<High|Moderate|Low|None>",
  "summary": "<1-2 sentence plain-English summary for the patient>"
}}

Rules:
- Only include pairs that have a documented interaction
- If no interactions exist return interactions=[] and overall_risk="None"
- Do NOT include interactions between items both already in CURRENT MEDICATIONS
  unless a new addition changes the risk profile
"""


def check_interactions(medications: list[str], additions: list[str]) -> dict:
    """
    Check for drug/supplement interactions.

    Args:
        medications: List of current medication names.
        additions:   List of suggested supplements + new medications.

    Returns:
        Structured interaction report.
    """
    empty = {"interactions": [], "overall_risk": "None", "summary": "No interactions identified."}

    medications = medications or []
    additions = additions or []
    all_items = [m for m in medications if m] + [a for a in additions if a]
    if len(all_items) < 2:
        return empty

    prompt = PROMPT_TEMPLATE.format(
        medications="\n".join(f"- {m}" for m in medications) if medications else "- None reported",
        additions="\n".join(f"- {a}" for a in additions) if additions else "- None suggested",
    )

    result = generate_json(TEXT_MODEL, prompt, SYSTEM)
    result.setdefault("interactions", [])
    result.setdefault("overall_risk", "None")
    result.setdefault("summary", "")
    return result
