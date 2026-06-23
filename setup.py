"""Quick setup script — pulls required Ollama models and installs Python deps."""
import subprocess
import sys


MODELS = ["llama3.2:3b", "llava:7b"]


def run(cmd: list[str]) -> int:
    return subprocess.call(cmd)


def main() -> None:
    print("=== Medical Predictor Setup ===\n")

    # 1. Python deps
    print("[1/2] Installing Python dependencies...")
    ret = run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    if ret != 0:
        print("pip install failed — check your Python environment.")
        sys.exit(1)

    # 2. Ollama models
    print("\n[2/2] Pulling Ollama models (this may take a while on first run)...")
    for model in MODELS:
        print(f"  ollama pull {model}")
        ret = run(["ollama", "pull", model])
        if ret != 0:
            print(f"  WARNING: Failed to pull {model}. Make sure Ollama is installed and running.")

    print("\nSetup complete.")
    print("Run:  python main.py --text-file sample_inputs/sample_blood_report.txt --save")


if __name__ == "__main__":
    main()
