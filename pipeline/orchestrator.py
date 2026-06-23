"""
Pipeline orchestrator — wires Stage 1 → Stage 2 → Stage 3 → Stage 4.
"""
from pathlib import Path
from typing import Optional

from pipeline.text_parser import parse_text_report
from pipeline.image_analyzer import analyze_image
from pipeline.medical_analyzer import synthesize
from pipeline.drug_checker import check_interactions
from pipeline.trend_tracker import compute_trends
from utils.history_store import save_snapshot


def run_pipeline(
    text_input: str,
    image_paths: Optional[list[str | Path]] = None,
    medical_history: Optional[str] = None,
    env_data: Optional[dict] = None,
    patient_id: Optional[str] = None,
    verbose: bool = False,
) -> dict:
    """
    Run the full medical analysis pipeline.

    Args:
        text_input:       Raw text (blood report, symptoms, etc.).
        image_paths:      Optional list of image file paths.
        medical_history:  Optional free-text past medical history.
        env_data:         Optional environmental/geographical context dict.
        patient_id:       If provided, loads history for trend tracking and
                          saves this run for future comparisons.
        verbose:          Print intermediate results to stdout.

    Returns:
        {
            "text_data":    <Stage 1 output>,
            "image_data":   [<Stage 2 outputs>],
            "analysis":     <Stage 3 output>,
            "drug_check":   <Stage 4 output>,
            "trends":       <trend tracker output>,
        }
    """
    results: dict = {
        "text_data": {},
        "image_data": [],
        "analysis": {},
        "drug_check": {},
        "trends": {},
    }

    # --- Stage 1: parse text ---
    if verbose:
        print("\n[1/4] Parsing text report...")

    # Append medical history to the raw text so the parser captures it
    full_text = text_input.strip()
    if medical_history and medical_history.strip():
        full_text += f"\n\nPAST MEDICAL HISTORY:\n{medical_history.strip()}"

    results["text_data"] = parse_text_report(full_text)

    if verbose:
        import json
        print(json.dumps(results["text_data"], indent=2))

    # --- Stage 2: analyse images ---
    combined_image_data: dict | None = None
    if image_paths:
        for idx, img_path in enumerate(image_paths, 1):
            if verbose:
                print(f"\n[2/4] Analysing image {idx}/{len(image_paths)}: {img_path}")
            img_result = analyze_image(img_path)
            img_result["source_file"] = str(img_path)
            results["image_data"].append(img_result)

        combined_image_data = (
            results["image_data"][0]
            if len(results["image_data"]) == 1
            else {"images": results["image_data"]}
        )
    else:
        if verbose:
            print("\n[2/4] No images — skipping image analysis.")

    # --- Stage 3: synthesise ---
    if verbose:
        print("\n[3/4] Running medical synthesis...")
    results["analysis"] = synthesize(results["text_data"], combined_image_data, env_data)

    # --- Stage 4: drug interaction check ---
    if verbose:
        print("\n[4/4] Checking drug/supplement interactions...")
    # Use `or []` / `or {}` — .get(key, default) only fires when the key is MISSING,
    # not when it exists but is null. The LLM sometimes returns null for list fields.
    medications = results["text_data"].get("medications") or []
    recs = results["analysis"].get("recommendations") or {}
    additions = (recs.get("supplements") or []) + (recs.get("medical_actions") or [])
    results["drug_check"] = check_interactions(medications, additions)

    # --- Trend tracking ---
    if patient_id:
        results["trends"] = compute_trends(
            patient_id, results["text_data"].get("blood_markers") or {}
        )
        save_snapshot(patient_id, results)
    else:
        results["trends"] = {"has_history": False}

    return results
