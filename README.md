# Medical Predictor

A fully local AI-powered medical report analyser. No cloud, no subscriptions, no data leaves your machine.

---

## Features

- **Blood report parsing** — paste any lab report in any format; the LLM extracts structured values rather than relying on rigid regex patterns, handling different lab formats, units, and reference ranges automatically
- **Medical image analysis** — upload X-rays, MRIs, CT scans, or ultrasounds; a vision model identifies the modality, body region, and clinical findings
- **Medical history input** — past conditions, surgeries, and family history are fed into the analysis alongside the current report
- **Environmental context** — provide city, country, AQI, altitude, water quality, climate, and sun exposure; the model adjusts its interpretation accordingly (e.g. elevated haemoglobin is normal at high altitude; low sun exposure raises Vitamin D deficiency risk)
- **Drug & supplement interaction checking** — current medications are cross-referenced against suggested supplements and new medications before recommendations are finalised
- **Trend tracking** — assign a patient ID and every run is stored; subsequent runs show each blood marker as improving, stable, or worsening compared to the previous visit
- **Confidence alerts** — conditions with ≥ 95% confidence are surfaced with an explicit high-confidence alert in both the web UI and CLI
- **Web UI** — single-page interface served locally; no external CSS frameworks or CDN calls
- **CLI** — full terminal output with colour formatting via `rich`

---

## How it works

```
Text input (blood report + medical history)
              │
              ▼
   ┌─────────────────────┐
   │  Stage 1            │  llama3.2:3b
   │  Text Parser        │  Extracts structured JSON from any free-text input
   └──────────┬──────────┘
              │
              │  (optional)
Images ───────┤  ┌─────────────────────┐
              │  │  Stage 2            │  llava:7b
              └─►│  Image Analyzer     │  Identifies modality + extracts findings
                 └──────────┬──────────┘
                            │
              ┌─────────────┘
              │  + Environmental context
              ▼
   ┌─────────────────────────────────────┐
   │  Stage 3 — Medical Synthesizer      │  llama3.2:3b
   │  Conditions · Confidence scores     │
   │  Diet / lifestyle recommendations   │
   │  Red flags                          │
   └──────────┬──────────────────────────┘
              │
              ▼
   ┌─────────────────────┐
   │  Stage 4            │  llama3.2:3b
   │  Drug Checker       │  Interactions between current meds + suggestions
   └──────────┬──────────┘
              │
              ▼
   ┌─────────────────────┐
   │  Trend Tracker      │  Compares markers against stored patient history
   └─────────────────────┘
```

---

## Requirements

| Requirement | Notes |
|---|---|
| [Ollama](https://ollama.com) | Install it; the tray app starts the server automatically on Windows — no need to run `ollama serve` manually |
| Python 3.11 or 3.12 | Download from python.org — tick **"Add python.exe to PATH"** during install. Disable the Windows Store Python stub via Settings → App execution aliases |
| ~6 GB RAM | ~2 GB for text-only runs; ~6 GB peak when the vision model is loaded alongside the text model |

---

## Quick start

```powershell
# 1. Pull the Ollama models (server is already running via the tray app)
ollama pull llama3.2:3b   # ~2 GB — text parsing and synthesis
ollama pull llava:7b       # ~4 GB — image analysis (skip if low on disk)

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Launch the web UI
python main.py --web
# Open http://127.0.0.1:8000 in your browser
```

---

## CLI usage

```powershell
# Web UI (recommended)
python main.py --web

# Text from a file
python main.py --text-file sample_inputs/sample_blood_report.txt --save

# Inline text
python main.py --text "HbA1c 8.6%, LDL 4.7 mmol/L, BP 148/94, fatigue"

# With images
python main.py --text-file sample_inputs/sample_blood_report.txt --images chest.png brain_mri.jpg

# With patient ID (enables trend tracking across runs)
python main.py --text-file report.txt --patient-id JohnD_52 --save

# With a separate medical history file
python main.py --text-file report.txt --history-file history.txt

# All options
python main.py --help
```

---

## Web UI

The web interface is served locally at `http://127.0.0.1:8000`. It includes:

- **Blood report** — paste text directly or describe symptoms
- **Medical history** — past conditions, surgeries, family history
- **Image upload** — drag-and-drop or click to upload scans (JPEG / PNG)
- **Environmental context** (collapsible) — city, country, AQI, altitude, water quality, climate, sun exposure
- **Patient ID** — leave blank for a one-off analysis, or enter an ID to enable trend tracking
- **Results panel** — summary, conditions with confidence bars, trends vs previous visit, drug interactions, diet/lifestyle/supplement/medical action recommendations, red flags

No page reload — results stream into the right panel after the pipeline completes.

---

## Model configuration

Edit [`config/settings.py`](config/settings.py):

```python
TEXT_MODEL   = "llama3.2:3b"   # swap to "llama3.2:8b" for better accuracy
VISION_MODEL = "llava:7b"      # swap to "llava:13b" for better image analysis
CONFIDENCE_ALERT_THRESHOLD = 0.95
```

**Leaner (CPU-only, ~3 GB total):**
```python
TEXT_MODEL   = "phi3:mini"
VISION_MODEL = "moondream"
```

**Higher accuracy (~16 GB RAM/VRAM):**
```python
TEXT_MODEL   = "llama3.2:8b"
VISION_MODEL = "llava:13b"
```

---

## Why reference ranges differ between labs

The text parser reads the reference range printed on the actual report rather than comparing against a hardcoded table. This matters because:

- **Assay method** — HPLC vs immunoassay vs boronate affinity produce different calibration curves for the same marker (e.g. HbA1c)
- **Population calibration** — labs derive ranges from their local healthy population; baseline values for ferritin, Vitamin D, and haemoglobin vary by region
- **Altitude** — elevated haemoglobin and RBC are normal at high altitude; the environmental altitude field adjusts the model's interpretation
- **Age and sex stratification** — some labs split ranges by decade of age, others do not
- **Units** — glucose in mmol/L (UK/Australia) vs mg/dL (USA); TSH in mIU/L vs µIU/mL
- **Instrument manufacturer** — Siemens, Roche, and Abbott analysers ship with their own reagent kits and reference intervals

---

## Output format

The `--save` flag writes a timestamped JSON file to `reports/`:

```json
{
  "text_data": { ... },
  "image_data": [ ... ],
  "analysis": {
    "summary": "...",
    "possible_conditions": [
      {
        "name": "Type 2 Diabetes Mellitus",
        "icd10_code": "E11",
        "confidence": 0.97,
        "high_confidence_alert": true,
        "urgency": "Urgent",
        "supporting_evidence": [ ... ]
      }
    ],
    "recommendations": {
      "diet": [ ... ],
      "lifestyle": [ ... ],
      "supplements": [ ... ],
      "medical_actions": [ ... ]
    },
    "red_flags": [ ... ]
  },
  "drug_check": {
    "interactions": [ ... ],
    "overall_risk": "Moderate",
    "summary": "..."
  },
  "trends": {
    "has_history": true,
    "previous_date": "2025-12-01T10:23:00",
    "trends": [
      { "marker": "HbA1c", "previous": 7.8, "current": 8.6, "unit": "%", "direction": "worsening" }
    ],
    "worsening_count": 2,
    "improving_count": 1
  }
}
```

---

## Disclaimer

This tool is for informational purposes only. It is not a medical device and does not provide medical advice, diagnosis, or treatment. Always consult a qualified healthcare professional.
