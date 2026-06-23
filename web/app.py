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
import traceback
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from pipeline.orchestrator import run_pipeline
from utils.history_store import load_history, list_patients
from config.settings import BASE_DIR

app = FastAPI(title="Medical Predictor", docs_url=None, redoc_url=None)

static_dir = BASE_DIR / "web" / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

_TEMPLATE = (BASE_DIR / "web" / "templates" / "index.html").read_text(encoding="utf-8")


def _safe_serialise(obj):
    """Recursively coerce any non-JSON-serialisable value to a safe type."""
    if isinstance(obj, dict):
        return {k: _safe_serialise(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_safe_serialise(v) for v in obj]
    if isinstance(obj, Path):
        return str(obj)
    # numpy / pandas scalars that might sneak in
    try:
        json.dumps(obj)
        return obj
    except TypeError:
        return str(obj)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch any unhandled exception and return JSON so the browser doesn't
    receive an HTML error page that it then fails to parse as JSON."""
    tb = traceback.format_exc()
    # Print to server console for debugging
    print(f"\n[SERVER ERROR] {type(exc).__name__}: {exc}\n{tb}")
    return JSONResponse(
        status_code=500,
        content={"detail": f"{type(exc).__name__}: {exc}"},
    )


def _parse_env_text(text: str) -> dict:
    """Parse 'Key: value' lines from the environmental textarea into a dict."""
    result = {}
    for line in text.strip().splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if key and value:
            result[key] = value
    return result


@app.get("/", response_class=HTMLResponse)
async def index():
    return _TEMPLATE


@app.post("/analyze")
async def analyze(
    report_text: str = Form(""),
    medical_history: str = Form(""),
    patient_id: str = Form(""),
    env_text: str = Form(""),
    images: list[UploadFile] = File(default=[]),
):
    if not report_text.strip():
        return JSONResponse(status_code=400, content={"detail": "Report text is required."})

    env_data = _parse_env_text(env_text) or None

    tmp_dir = Path(tempfile.mkdtemp())
    image_paths: list[Path] = []
    pdf_text_parts: list[str] = []
    try:
        for upload in images:
            if not upload.filename:
                continue
            dest = tmp_dir / upload.filename
            with dest.open("wb") as f:
                shutil.copyfileobj(upload.file, f)

            if dest.suffix.lower() == ".pdf":
                # Route PDF: text pages → text parser, scanned pages → vision model
                from utils.pdf_extractor import extract_pdf
                pdf_text, pdf_images = extract_pdf(dest, tmp_dir)
                if pdf_text:
                    pdf_text_parts.append(pdf_text)
                image_paths.extend(pdf_images)
            else:
                image_paths.append(dest)

        # Merge any PDF-extracted text into the report text
        combined_text = report_text
        if pdf_text_parts:
            combined_text = report_text + "\n\n" + "\n\n".join(pdf_text_parts)

        result = run_pipeline(
            text_input=combined_text,
            image_paths=image_paths or None,
            medical_history=medical_history or None,
            env_data=env_data,
            patient_id=patient_id.strip() or None,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    return JSONResponse(content=_safe_serialise(result))


@app.get("/history/{patient_id}")
async def history(patient_id: str):
    data = load_history(patient_id)
    if not data:
        raise HTTPException(status_code=404, detail="No history found for this patient ID.")
    return JSONResponse(content=data)


@app.get("/patients")
async def patients():
    return JSONResponse(content=list_patients())


@app.delete("/history")
async def clear_all_history():
    from config.settings import DATA_DIR
    deleted = 0
    for f in DATA_DIR.glob("*.json"):
        f.unlink()
        deleted += 1
    return JSONResponse(content={"detail": f"Deleted {deleted} patient record(s)."})
