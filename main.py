#!/usr/bin/env python3
"""
Medical Predictor — local AI-powered medical report analyser.

Usage examples:
  # Launch the web UI (recommended)
  python main.py --web

  # Text only
  python main.py --text "Patient: 45yo male. HbA1c 8.2%, LDL 4.5 mmol/L, BP 145/92..."

  # Text from a file
  python main.py --text-file sample_inputs/sample_blood_report.txt

  # With images
  python main.py --text-file sample_inputs/blood.txt --images scan.png xray.jpg

  # Interactive mode (no arguments)
  python main.py
"""
import argparse
import sys
from pathlib import Path

from utils.model_check import check_models
from utils.report_formatter import print_report, save_report
from pipeline.orchestrator import run_pipeline


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Local AI medical report analyser",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--web", action="store_true", help="Launch the web UI")
    p.add_argument("--host", default="127.0.0.1", help="Web UI host (default: 127.0.0.1)")
    p.add_argument("--port", type=int, default=8000, help="Web UI port (default: 8000)")

    text_group = p.add_mutually_exclusive_group()
    text_group.add_argument("--text", "-t", metavar="TEXT")
    text_group.add_argument("--text-file", "-f", metavar="FILE")

    p.add_argument("--history-file", metavar="FILE", help="Path to a medical history text file")
    p.add_argument("--images", "-i", nargs="+", metavar="IMAGE")
    p.add_argument("--patient-id", metavar="ID", help="Patient ID for trend tracking")
    p.add_argument("--save", "-s", action="store_true", help="Save JSON report to reports/")
    p.add_argument("--verbose", "-v", action="store_true")
    p.add_argument("--no-check", action="store_true", help="Skip model availability check")
    return p.parse_args()


def get_text_input(args: argparse.Namespace) -> str:
    if args.text:
        return args.text
    if args.text_file:
        path = Path(args.text_file)
        if not path.exists():
            print(f"[ERROR] File not found: {args.text_file}")
            sys.exit(1)
        return path.read_text(encoding="utf-8")
    print("Medical Predictor — Local AI Analysis")
    print("=" * 40)
    print("Paste or type your report. Enter a blank line then EOF (Ctrl-Z on Windows).\n")
    lines = []
    try:
        while True:
            lines.append(input())
    except EOFError:
        pass
    return "\n".join(lines)


def main() -> None:
    args = parse_args()

    # ── Web UI mode ──
    if args.web:
        import uvicorn
        from web.app import app
        print(f"Starting web UI at http://{args.host}:{args.port}")
        print("Press Ctrl+C to stop.\n")
        uvicorn.run(app, host=args.host, port=args.port)
        return

    # ── CLI mode ──
    has_images = bool(args.images)
    if not args.no_check:
        print("Checking Ollama models...")
        if not check_models(require_vision=has_images):
            sys.exit(1)
        print("Models OK.\n")

    text_input = get_text_input(args)
    if not text_input.strip():
        print("[ERROR] No input text provided.")
        sys.exit(1)

    medical_history = None
    if args.history_file:
        hpath = Path(args.history_file)
        if not hpath.exists():
            print(f"[ERROR] History file not found: {args.history_file}")
            sys.exit(1)
        medical_history = hpath.read_text(encoding="utf-8")

    image_paths: list[Path] = []
    if has_images:
        for img in args.images:
            p = Path(img)
            if not p.exists():
                print(f"[ERROR] Image not found: {img}")
                sys.exit(1)
            image_paths.append(p)

    result = run_pipeline(
        text_input=text_input,
        image_paths=image_paths or None,
        medical_history=medical_history,
        patient_id=args.patient_id,
        verbose=args.verbose,
    )

    print_report(result)

    alerts = [
        c for c in result["analysis"].get("possible_conditions", [])
        if c.get("high_confidence_alert")
    ]
    if alerts:
        print("\n" + "!" * 60)
        print("HIGH CONFIDENCE ALERTS (≥95%)")
        for c in alerts:
            print(f"  • {c['name']}  —  {c['confidence'] * 100:.1f}% confidence")
        print("!" * 60)
        print("Please consult a healthcare professional promptly.\n")

    dc = result.get("drug_check", {})
    if dc.get("overall_risk") in ("High", "Moderate"):
        print(f"\n[DRUG INTERACTION WARNING] Overall risk: {dc['overall_risk']}")
        print(dc.get("summary", ""))

    if args.save:
        out = save_report(result)
        print(f"\nReport saved to: {out}")


if __name__ == "__main__":
    main()
