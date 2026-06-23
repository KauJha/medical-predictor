"""
Terminal and file report formatter.

Uses `rich` for coloured terminal output when available,
falls back to plain text if not installed.
"""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich import box
    from rich.text import Text
    _RICH = True
except ImportError:
    _RICH = False

from config.settings import CONFIDENCE_ALERT_THRESHOLD, REPORTS_DIR


def _urgency_colour(urgency: str) -> str:
    return {
        "Immediate": "bold red",
        "Urgent": "red",
        "Routine": "yellow",
        "Monitor": "cyan",
        "None": "green",
    }.get(urgency, "white")


def _confidence_bar(conf: float, width: int = 20) -> str:
    filled = int(conf * width)
    return "█" * filled + "░" * (width - filled)


def print_report(pipeline_output: dict) -> None:
    """Pretty-print the full pipeline result to the terminal."""
    analysis = pipeline_output.get("analysis", {})
    text_data = pipeline_output.get("text_data", {})
    image_data = pipeline_output.get("image_data", [])

    if _RICH:
        _print_rich(analysis, text_data, image_data)
    else:
        _print_plain(analysis, text_data, image_data)


def _print_rich(analysis: dict, text_data: dict, image_data: list) -> None:
    console = Console()

    console.rule("[bold blue]Medical Analysis Report[/bold blue]")
    console.print(f"[dim]Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}[/dim]\n")

    # Summary
    console.print(
        Panel(analysis.get("summary", ""), title="[bold]Summary[/bold]", border_style="blue")
    )

    # Red flags
    red_flags = analysis.get("red_flags", [])
    if red_flags:
        console.print(Panel(
            "\n".join(f"[bold red]⚠  {f}[/bold red]" for f in red_flags),
            title="[bold red]Red Flags — Seek Immediate Attention[/bold red]",
            border_style="red",
        ))

    # Conditions table
    conditions = analysis.get("possible_conditions", [])
    if conditions:
        table = Table(title="Possible Conditions", box=box.ROUNDED, show_lines=True)
        table.add_column("Condition", style="bold")
        table.add_column("ICD-10")
        table.add_column("Confidence")
        table.add_column("Urgency")
        table.add_column("Evidence")

        for c in conditions:
            conf = c.get("confidence", 0)
            bar = _confidence_bar(conf)
            conf_str = f"{conf * 100:.1f}% {bar}"
            alert = " [blink bold red]⚠ HIGH CONFIDENCE[/blink bold red]" if c.get("high_confidence_alert") else ""
            evidence = "\n".join(f"• {e}" for e in c.get("supporting_evidence", []))
            urgency = c.get("urgency", "")
            table.add_row(
                f"{c.get('name', '')}{alert}",
                c.get("icd10_code") or "—",
                conf_str,
                Text(urgency, style=_urgency_colour(urgency)),
                evidence,
            )

        console.print(table)

    # Recommendations
    recs = analysis.get("recommendations", {})
    if any(recs.values()):
        console.rule("[bold green]Recommendations[/bold green]")

    for section, icon in [("diet", "🥗"), ("lifestyle", "🏃"), ("supplements", "💊"), ("medical_actions", "🏥")]:
        items = recs.get(section, [])
        if items:
            console.print(f"\n[bold]{icon} {section.replace('_', ' ').title()}[/bold]")
            for item in items:
                console.print(f"  • {item}")

    # Image findings
    if image_data:
        console.rule("[bold cyan]Imaging Findings[/bold cyan]")
        for img in image_data:
            console.print(
                f"\n[bold]File:[/bold] {img.get('source_file', 'unknown')}  "
                f"[bold]Modality:[/bold] {img.get('modality')}  "
                f"[bold]Region:[/bold] {img.get('body_region')}"
            )
            for obs in img.get("observations", []):
                console.print(f"  • {obs}")
            findings = img.get("potential_findings", [])
            if findings:
                ftable = Table(box=box.SIMPLE)
                ftable.add_column("Finding")
                ftable.add_column("Severity")
                ftable.add_column("Confidence")
                for f in findings:
                    ftable.add_row(
                        f.get("finding", ""),
                        f.get("severity", ""),
                        f"{f.get('confidence', 0) * 100:.1f}%",
                    )
                console.print(ftable)

    # Disclaimer
    console.print(f"\n[dim italic]{analysis.get('disclaimer', '')}[/dim italic]")
    console.rule()


def _print_plain(analysis: dict, text_data: dict, image_data: list) -> None:
    sep = "=" * 70
    print(f"\n{sep}")
    print("MEDICAL ANALYSIS REPORT")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(sep)
    print(f"\nSUMMARY\n{analysis.get('summary', '')}")

    red_flags = analysis.get("red_flags", [])
    if red_flags:
        print("\n*** RED FLAGS — SEEK IMMEDIATE ATTENTION ***")
        for f in red_flags:
            print(f"  ! {f}")

    print("\nPOSSIBLE CONDITIONS")
    print("-" * 40)
    for c in analysis.get("possible_conditions", []):
        conf = c.get("confidence", 0)
        alert = " <<< HIGH CONFIDENCE ALERT" if c.get("high_confidence_alert") else ""
        print(f"  {c.get('name')} ({conf * 100:.1f}%){alert}")
        print(f"    Urgency: {c.get('urgency')}  ICD-10: {c.get('icd10_code') or 'N/A'}")
        for e in c.get("supporting_evidence", []):
            print(f"    - {e}")

    recs = analysis.get("recommendations", {})
    print("\nRECOMMENDATIONS")
    print("-" * 40)
    for section in ("diet", "lifestyle", "supplements", "medical_actions"):
        items = recs.get(section, [])
        if items:
            print(f"\n  {section.upper()}")
            for item in items:
                print(f"    • {item}")

    if image_data:
        print("\nIMAGING FINDINGS")
        print("-" * 40)
        for img in image_data:
            print(f"  [{img.get('modality')} / {img.get('body_region')}]  {img.get('source_file', '')}")
            for obs in img.get("observations", []):
                print(f"    • {obs}")

    print(f"\n{analysis.get('disclaimer', '')}")
    print(sep)


def save_report(pipeline_output: dict, filename: str | None = None) -> Path:
    """Save the full pipeline output as a JSON file in the reports directory."""
    if filename is None:
        filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out_path = REPORTS_DIR / filename
    out_path.write_text(json.dumps(pipeline_output, indent=2), encoding="utf-8")
    return out_path
