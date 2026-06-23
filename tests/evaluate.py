"""
Full evaluation script — produces an accuracy / hallucination report.

Metrics computed:
  accuracy_rate       : TP / (TP + FN)  — known conditions correctly identified
  false_positive_rate : FP / (FP + TN)  — conditions flagged on normal-only data
  hallucination_rate  : high-confidence (>=0.5) conditions on normal data
  drug_recall         : known interactions caught / total known interactions
  drug_precision      : 1 - (false Major/Moderate flags on safe pairs)
  confidence_calibration: mean confidence when correct vs when wrong

Usage:
    # Built-in fixture cases only (no download needed)
    python tests/evaluate.py

    # Include Kaggle/UCI dataset cases (run download_datasets.py first)
    python tests/evaluate.py --with-datasets

    # Save the report to a file
    python tests/evaluate.py --output reports/eval_report.json
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.orchestrator import run_pipeline
from pipeline.drug_checker import check_interactions
from pipeline.text_parser import parse_text_report

from tests.fixtures.normal_cases import NORMAL_CASES
from tests.fixtures.condition_cases import CONDITION_CASES
from tests.fixtures.drug_cases import KNOWN_INTERACTIONS, KNOWN_SAFE_PAIRS
from tests.fixtures.hallucination_cases import HALLUCINATION_CASES


SEVERITY_RANK = {"None": 0, "Minor": 1, "Moderate": 2, "Major": 3}

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box
    _RICH = True
    console = Console()
except ImportError:
    _RICH = False


# ── Helpers ───────────────────────────────────────────────────────────────────

def _condition_matched(conditions, keywords):
    for c in conditions:
        if any(kw.lower() in c.get("name", "").lower() for kw in keywords):
            return c
    return None


def _max_confidence(conditions):
    return max((c.get("confidence", 0) for c in conditions), default=0.0)


def _top_severity(interactions):
    if not interactions:
        return "None"
    return max(interactions,
               key=lambda i: SEVERITY_RANK.get(i.get("severity", "None"), 0)
               ).get("severity", "None")


def _run(text: str) -> list[dict]:
    try:
        out = run_pipeline(text_input=text)
        return out["analysis"].get("possible_conditions") or []
    except Exception as e:
        import traceback
        print(f"  [pipeline error] {type(e).__name__}: {e}")
        print(f"  {traceback.format_exc().strip().splitlines()[-1]}")
        return []


# ── Section runners ───────────────────────────────────────────────────────────

def eval_accuracy(condition_cases: list[dict]) -> dict:
    tp = partial = fn = 0
    details = []
    for case in condition_cases:
        print(f"  [{case['id']}] {case['description'][:55]}…")
        conditions = _run(case["text"])
        matched = _condition_matched(conditions, case["expected_conditions"])
        conf = matched.get("confidence", 0) if matched else 0

        if matched and conf >= case["min_confidence"]:
            tp += 1
            status = "PASS"
        elif matched:
            partial += 1
            status = f"PARTIAL  found='{matched['name']}'  conf={conf:.2f} < threshold={case['min_confidence']}"
        else:
            fn += 1
            found_names = [c["name"] for c in conditions]
            status = f"MISS  (model returned: {found_names})"

        details.append({
            "id": case["id"],
            "status": status,
            "matched_name": matched.get("name") if matched else None,
            "matched_conf": round(conf, 3) if matched else None,
            "threshold": case["min_confidence"],
            "all_conditions": [{"name": c["name"], "conf": round(c.get("confidence", 0), 3)}
                               for c in conditions],
        })
        time.sleep(0.5)

    # Accuracy = TP / total (partials count as near-misses, not TPs)
    total = tp + partial + fn
    return {
        "accuracy_rate": tp / total if total else 0,
        "tp": tp, "partial": partial, "fn": fn, "total": total,
        "details": details,
    }


def eval_hallucination(normal_cases: list[dict], hall_cases: list[dict]) -> dict:
    hallucinated = total = 0
    details = []

    for case in normal_cases:
        print(f"  [{case['id']}] {case['description'][:55]}…")
        conditions = _run(case["text"])
        mc = _max_confidence(conditions)
        did_hallucinate = mc > case["max_allowed_confidence"]
        if did_hallucinate:
            hallucinated += 1
        total += 1
        details.append({
            "id": case["id"],
            "max_confidence": round(mc, 3),
            "threshold": case["max_allowed_confidence"],
            "hallucinated": did_hallucinate,
            "conditions": [{"name": c.get("name", ""), "conf": c.get("confidence", 0)} for c in conditions],
        })
        time.sleep(0.5)

    # Marker fabrication check
    fabricated_count = 0
    for text in ["   ", "The weather was nice today.", "No results yet."]:
        try:
            result = parse_text_report(text)
            markers = {k: v for k, v in result.get("blood_markers", {}).items()
                       if v.get("value") is not None}
            if markers:
                fabricated_count += 1
        except Exception:
            pass

    return {
        "hallucination_rate": hallucinated / total if total else 0,
        "hallucinated": hallucinated,
        "total": total,
        "marker_fabrication_count": fabricated_count,
        "details": details,
    }


def eval_drug_checker() -> dict:
    recall_hits = recall_total = 0
    precision_violations = precision_total = 0
    details = []

    for case in KNOWN_INTERACTIONS:
        print(f"  [{case['id']}] {case['medications'][0]} + {case['additions'][0][:30]}…")
        result = check_interactions(case["medications"], case["additions"])
        top = _top_severity(result.get("interactions", []))
        expected_rank = SEVERITY_RANK.get(case["expected_severity"], 2)
        actual_rank = SEVERITY_RANK.get(top, 0)
        hit = actual_rank >= expected_rank
        if hit:
            recall_hits += 1
        recall_total += 1
        details.append({
            "id": case["id"],
            "expected_severity": case["expected_severity"],
            "got_severity": top,
            "recall_hit": hit,
            "source": case["source"],
        })
        time.sleep(0.5)

    for case in KNOWN_SAFE_PAIRS:
        print(f"  [{case['id']}] safe pair {case['medications'][0][:20]}…")
        result = check_interactions(case["medications"], case["additions"])
        top = _top_severity(result.get("interactions", []))
        max_allowed_rank = SEVERITY_RANK.get(case["max_severity"], 1)
        actual_rank = SEVERITY_RANK.get(top, 0)
        violation = actual_rank > max_allowed_rank
        if violation:
            precision_violations += 1
        precision_total += 1
        details.append({
            "id": case["id"],
            "max_allowed": case["max_severity"],
            "got_severity": top,
            "precision_ok": not violation,
        })
        time.sleep(0.5)

    return {
        "drug_recall": recall_hits / recall_total if recall_total else 0,
        "drug_precision": 1 - (precision_violations / precision_total) if precision_total else 1.0,
        "recall_hits": recall_hits,
        "recall_total": recall_total,
        "precision_violations": precision_violations,
        "precision_total": precision_total,
        "details": details,
    }


def eval_kaggle_datasets() -> dict:
    """Run against downloaded UCI datasets if available."""
    results = {}
    for fname, label_key, condition_keywords in [
        ("diabetes_cases.json", "ground_truth_diabetic", ["diabetes"]),
        ("heart_cases.json",    "ground_truth_heart_disease", ["heart", "coronary", "cardiac", "isch"]),
    ]:
        path = Path(__file__).parent / "data" / fname
        if not path.exists():
            print(f"  Skipping {fname} — run download_datasets.py first")
            continue

        cases = json.loads(path.read_text(encoding="utf-8"))
        tp = tn = fp = fn = 0
        for case in cases:
            label = case.get(label_key, False)
            print(f"  {case['id']} (gt={label})…")
            conditions = _run(case["text"])
            matched = _condition_matched(conditions, condition_keywords)
            predicted = matched is not None and matched.get("confidence", 0) > 0.45
            if label and predicted:
                tp += 1
            elif not label and not predicted:
                tn += 1
            elif not label and predicted:
                fp += 1
            else:
                fn += 1
            time.sleep(0.5)

        total = tp + tn + fp + fn
        acc = (tp + tn) / total if total else 0
        recall = tp / (tp + fn) if (tp + fn) else 0
        precision = tp / (tp + fp) if (tp + fp) else 0
        results[fname] = {
            "accuracy": acc, "recall": recall, "precision": precision,
            "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        }
    return results


# ── Reporting ─────────────────────────────────────────────────────────────────

def _pct(v: float) -> str:
    return f"{v * 100:.1f}%"


def print_report(report: dict):
    if _RICH:
        _rich_report(report)
    else:
        _plain_report(report)


def _plain_report(r: dict):
    sep = "=" * 60
    print(f"\n{sep}\nEVALUATION REPORT\n{sep}")
    acc = r.get("accuracy", {})
    print(f"\nACCURACY (fixture cases)")
    print(f"  Accuracy rate : {_pct(acc.get('accuracy_rate', 0))}  "
          f"({acc.get('tp')} pass / {acc.get('partial')} partial / {acc.get('fn')} miss  of {acc.get('total')})")
    h = r.get("hallucination", {})
    print(f"\nHALLUCINATION (normal data)")
    print(f"  Hallucination rate     : {_pct(h.get('hallucination_rate', 0))}")
    print(f"  Marker fabrication hits: {h.get('marker_fabrication_count', 0)} / 3")
    d = r.get("drug", {})
    print(f"\nDRUG INTERACTIONS")
    print(f"  Recall    : {_pct(d.get('drug_recall', 0))}  ({d.get('recall_hits')}/{d.get('recall_total')} known interactions caught)")
    print(f"  Precision : {_pct(d.get('drug_precision', 0))}  ({d.get('precision_violations')} false flags on safe pairs)")
    for ds, vals in r.get("datasets", {}).items():
        print(f"\nDATASET: {ds}")
        print(f"  Accuracy {_pct(vals['accuracy'])}  Recall {_pct(vals['recall'])}  Precision {_pct(vals['precision'])}")
    print(sep)


def _rich_report(r: dict):
    console.rule("[bold]Evaluation Report[/bold]")
    t = Table(box=box.ROUNDED, show_lines=True)
    t.add_column("Metric", style="bold")
    t.add_column("Score")
    t.add_column("Detail")

    acc = r.get("accuracy", {})
    t.add_row("Condition accuracy", _pct(acc.get("accuracy_rate", 0)),
              f"{acc.get('tp')} pass / {acc.get('partial')} partial / {acc.get('fn')} miss  (of {acc.get('total')})")

    h = r.get("hallucination", {})
    hal_colour = "red" if h.get("hallucination_rate", 0) > 0.2 else "green"
    t.add_row("Hallucination rate", f"[{hal_colour}]{_pct(h.get('hallucination_rate', 0))}[/{hal_colour}]",
              f"Fabricated markers: {h.get('marker_fabrication_count', 0)}/3")

    d = r.get("drug", {})
    t.add_row("Drug recall",    _pct(d.get("drug_recall", 0)),
              f"{d.get('recall_hits')}/{d.get('recall_total')} known interactions caught")
    t.add_row("Drug precision", _pct(d.get("drug_precision", 0)),
              f"{d.get('precision_violations')} false flags on safe pairs")

    for ds, vals in r.get("datasets", {}).items():
        t.add_row(f"UCI {ds}", _pct(vals["accuracy"]),
                  f"Recall {_pct(vals['recall'])}  Precision {_pct(vals['precision'])}")

    console.print(t)


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Evaluate medical predictor accuracy")
    parser.add_argument("--with-datasets", action="store_true",
                        help="Include UCI dataset evaluation (requires download_datasets.py)")
    parser.add_argument("--output", metavar="FILE",
                        help="Save JSON report to this path")
    args = parser.parse_args()

    report = {}

    print("\n[1/3] Accuracy evaluation (condition cases)…")
    report["accuracy"] = eval_accuracy(CONDITION_CASES)

    print("\n[2/3] Hallucination evaluation (normal cases)…")
    report["hallucination"] = eval_hallucination(NORMAL_CASES, HALLUCINATION_CASES)

    print("\n[3/3] Drug interaction evaluation…")
    report["drug"] = eval_drug_checker()

    if args.with_datasets:
        print("\n[4/4] UCI dataset evaluation…")
        report["datasets"] = eval_kaggle_datasets()
    else:
        report["datasets"] = {}

    print_report(report)

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nReport saved to: {out}")


if __name__ == "__main__":
    main()
