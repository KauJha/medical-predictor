from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

# Ollama endpoint — assumes `ollama serve` is running locally
OLLAMA_BASE_URL = "http://localhost:11434"

# Models — change to larger variants if you have more RAM/VRAM
TEXT_MODEL = "llama3.2:3b"        # ~2 GB — parses text reports & final synthesis
VISION_MODEL = "llava:7b"          # ~4 GB — image type detection + findings

# Pipeline behaviour
CONFIDENCE_ALERT_THRESHOLD = 0.95  # Flag conditions above this level
MAX_RETRIES = 3                     # LLM call retries on malformed JSON
REQUEST_TIMEOUT = 120               # seconds

# Output
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

# Patient history storage
DATA_DIR = BASE_DIR / "data" / "patients"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Web UI
WEB_HOST = "127.0.0.1"
WEB_PORT = 8000
