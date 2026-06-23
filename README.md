# Medical Predictor

A fully local AI-powered medical report analyser. No cloud, no data leaves your machine.

## How it works

```
Raw text (blood report / symptoms)
        │
        ▼
┌───────────────────┐
│  Stage 1          │  llama3.2:3b (~2 GB)
│  Text Parser      │  Extracts structured values from any free-text input
└────────┬──────────┘
         │
         │   (optional)
Medical  │  ┌───────────────────┐
images ──┼─►│  Stage 2          │  llava:7b (~4 GB)
         │  │  Image Analyzer   │  Identifies modality + extracts findings
         │  └────────┬──────────┘
         │           │
         ▼           ▼
┌───────────────────────────────┐
│  Stage 3 — Medical Synthesizer│  llama3.2:3b
│  Combines all data →          │
│  • Possible conditions        │
│  • Confidence scores          │
│  • Diet / lifestyle recs      │
│  • Red flags                  │
└───────────────────────────────┘
```

Conditions with **≥ 95% confidence** trigger an explicit alert in the output.

---

## Requirements

| Requirement | Notes |
|---|---|
| [Ollama](https://ollama.com) | Must be installed and `ollama serve` running |
| Python 3.11+ | Standard library + `requests`, `rich`, `Pillow` |
| RAM | ~2 GB for text-only; ~6 GB peak when vision model is loaded |

---

## Quick start

```bash
# 1. Install Python deps + pull Ollama models
python setup.py

# 2. Run with the sample blood report
python main.py --text-file sample_inputs/sample_blood_report.txt --save

# 3. Run with an image (X-ray / MRI / CT)
python main.py --text-file sample_inputs/sample_blood_report.txt --images chest_xray.png --save

# 4. Interactive mode (no arguments)
python main.py
```

---

## CLI reference

```
python main.py [OPTIONS]

  -t TEXT          Medical report as a string
  -f FILE          Path to text file containing the report
  -i IMAGE [...]   One or more image files (JPEG, PNG)
  -s               Save full JSON report to reports/
  -v               Print intermediate pipeline output
  --no-check       Skip Ollama model availability check
```

---

## Model configuration

Edit [`config/settings.py`](config/settings.py) to change models:

```python
TEXT_MODEL   = "llama3.2:3b"   # swap to "llama3.2:8b" for better accuracy
VISION_MODEL = "llava:7b"      # swap to "llava:13b" or "llama3.2-vision:11b"
CONFIDENCE_ALERT_THRESHOLD = 0.95
```

**Leaner setup (CPU-only, ~3 GB total):**
```python
TEXT_MODEL   = "phi3:mini"
VISION_MODEL = "moondream"
```

**Higher accuracy (requires ~16 GB RAM/VRAM):**
```python
TEXT_MODEL   = "llama3.2:8b"
VISION_MODEL = "llava:13b"
```

---

## Output format

The `--save` flag writes a JSON file to `reports/` with:

```json
{
  "text_data":  { ... },          // Stage 1 structured extraction
  "image_data": [ ... ],          // Stage 2 imaging findings per file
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
    "red_flags": [ ... ],
    "disclaimer": "..."
  }
}
```

---

## Disclaimer

This tool is for **informational purposes only**. It is not a medical device and
does not provide medical advice, diagnosis, or treatment. Always consult a
qualified healthcare professional.
