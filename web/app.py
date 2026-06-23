"""
FastAPI web server — serves the single-page UI and the /analyze endpoint.

Run with:
    python -m uvicorn web.app:app --host 127.0.0.1 --port 8000 --reload
or:
    python main.py --web
"""
import json
import shutil
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from pipeline.orchestrator import run_pipeline
from utils.history_store import load_history, list_patients
from config.settings import BASE_DIR

app = FastAPI(title="Medical Predictor", docs_url=None, redoc_url=None)

# Serve static files (CSS/JS bundled into the single HTML template instead,
# but keep the mount in case assets are added later)
static_dir = BASE_DIR / "web" / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

_TEMPLATE = (BASE_DIR / "web" / "templates" / "index.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
async def index():
    return _TEMPLATE


@app.post("/analyze")
async def analyze(
    report_text: str = Form(""),
    medical_history: str = Form(""),
    patient_id: str = Form(""),
    # Environmental fields
    env_city: str = Form(""),
    env_country: str = Form(""),
    env_aqi: str = Form(""),
    env_water_quality: str = Form(""),
    env_altitude: str = Form(""),
    env_climate: str = Form(""),
    env_sun_exposure: str = Form(""),
    # Images
    images: list[UploadFile] = File(default=[]),
):
    if not report_text.strip():
        raise HTTPException(status_code=400, detail="Report text is required.")

    # Build env_data dict (only include fields that were filled in)
    env_data: dict | None = None
    env_fields = {
        "city": env_city, "country": env_country,
        "aqi": env_aqi, "water_quality": env_water_quality,
        "altitude_m": env_altitude, "climate": env_climate,
        "sun_exposure": env_sun_exposure,
    }
    filled = {k: v for k, v in env_fields.items() if v.strip()}
    if filled:
        env_data = filled

    # Save uploaded images to temp files
    tmp_dir = Path(tempfile.mkdtemp())
    image_paths: list[Path] = []
    try:
        for upload in images:
            if upload.filename:
                dest = tmp_dir / upload.filename
                with dest.open("wb") as f:
                    shutil.copyfileobj(upload.file, f)
                image_paths.append(dest)

        result = run_pipeline(
            text_input=report_text,
            image_paths=image_paths or None,
            medical_history=medical_history or None,
            env_data=env_data,
            patient_id=patient_id.strip() or None,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    return JSONResponse(content=result)


@app.get("/history/{patient_id}")
async def history(patient_id: str):
    data = load_history(patient_id)
    if not data:
        raise HTTPException(status_code=404, detail="No history found for this patient ID.")
    return JSONResponse(content=data)


@app.get("/patients")
async def patients():
    return JSONResponse(content=list_patients())
