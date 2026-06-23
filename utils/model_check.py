"""
Startup check — verifies required Ollama models are available
and prints pull instructions if any are missing.
"""
from utils.ollama_client import list_local_models, OllamaError
from config.settings import TEXT_MODEL, VISION_MODEL


def check_models(require_vision: bool = False) -> bool:
    """
    Returns True if all required models are present, False otherwise.
    Prints actionable instructions for any missing models.
    """
    try:
        available = list_local_models()
    except OllamaError as e:
        print(f"\n[ERROR] {e}")
        print("Install Ollama from https://ollama.com and run `ollama serve`.")
        return False

    ok = True
    needed = [TEXT_MODEL]
    if require_vision:
        needed.append(VISION_MODEL)

    for model in needed:
        # Ollama names can be "llama3.2:3b" or just "llama3.2" — match prefix
        matched = any(a == model or a.startswith(model.split(":")[0]) for a in available)
        if not matched:
            print(f"\n[MISSING MODEL] {model}")
            print(f"  Run:  ollama pull {model}")
            ok = False

    return ok
