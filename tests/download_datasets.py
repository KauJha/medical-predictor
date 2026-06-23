"""
Downloads real-world medical datasets and converts them into test cases
the evaluate.py script can consume.

Datasets used:
  1. Pima Indians Diabetes Database
     Source : UCI ML Repository (CC BY 4.0)
     URL    : https://archive.ics.uci.edu/ml/datasets/diabetes
     Fields : Glucose, BMI, Age, DiabetesPedigreeFunction, Outcome (0/1)

  2. UCI Heart Disease (Cleveland)
     Source : UCI ML Repository (CC BY 4.0)
     URL    : https://archive.ics.uci.edu/ml/datasets/heart+disease
     Fields : age, sex, trestbps (resting BP), chol, fbs, thalach, target (0/1)

Both datasets are freely available without a Kaggle account.

Usage:
    python tests/download_datasets.py

Outputs:
    tests/data/diabetes_cases.json
    tests/data/heart_cases.json
"""
import csv
import io
import json
import sys
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

PIMA_URL = (
    "https://raw.githubusercontent.com/jbrownlee/Datasets/master/pima-indians-diabetes.data.csv"
)
HEART_URL = (
    "https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.cleveland.data"
)

MAX_CASES = 40   # cases per dataset to convert (keeps file sizes small)


# ── Pima Diabetes ─────────────────────────────────────────────────────────────

PIMA_COLS = [
    "Pregnancies", "Glucose_mgdL", "BloodPressure", "SkinThickness",
    "Insulin", "BMI", "DiabetesPedigreeFunction", "Age", "Outcome"
]

def _glucose_mgdl_to_mmol(mg: float) -> float:
    return round(mg / 18.0, 2)

def _bp_to_systolic(bp: float) -> int:
    # Dataset only has diastolic-ish values; treat as systolic approximation
    return int(bp)

def pima_row_to_case(row: dict, idx: int) -> dict:
    glucose_mmol = _glucose_mgdl_to_mmol(float(row["Glucose_mgdL"]))
    outcome = int(row["Outcome"])
    age = int(row["Age"])
    bmi = float(row["BMI"])

    # Rough HbA1c estimate from fasting glucose (Rohlfing formula approximation)
    # HbA1c ≈ (fasting_glucose_mmol × 1.59) + 2.59  — very rough, for test generation only
    hba1c_est = round(glucose_mmol * 1.59 + 2.59, 1)
    hba1c_est = min(hba1c_est, 14.0)  # cap at physiological max

    text = f"""Patient: {age}-year-old female.
BMI: {bmi} kg/m².
Fasting glucose: {glucose_mmol} mmol/L (reference: 3.9–5.5 mmol/L).
Estimated HbA1c: {hba1c_est}% (reference: <5.7%).
Blood pressure: {_bp_to_systolic(float(row['BloodPressure']))}/80 mmHg.
Pregnancies: {row['Pregnancies']}.
"""
    return {
        "id": f"pima_{idx:03d}",
        "source": "Pima Indians Diabetes Database — UCI ML Repository",
        "text": text,
        "ground_truth_diabetic": outcome == 1,
        "glucose_mmol": glucose_mmol,
        "hba1c_estimate": hba1c_est,
    }


def download_pima() -> list[dict]:
    print("Downloading Pima Diabetes dataset…")
    with urllib.request.urlopen(PIMA_URL, timeout=30) as resp:
        content = resp.read().decode()
    reader = csv.DictReader(io.StringIO(content), fieldnames=PIMA_COLS)
    cases = []
    for i, row in enumerate(reader):
        if i >= MAX_CASES:
            break
        try:
            cases.append(pima_row_to_case(row, i))
        except (ValueError, ZeroDivisionError):
            continue
    return cases


# ── Heart Disease (Cleveland) ─────────────────────────────────────────────────

HEART_COLS = [
    "age", "sex", "cp", "trestbps", "chol_mgdl", "fbs",
    "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal", "target"
]

def _chol_mgdl_to_mmol(mg: float) -> float:
    return round(mg / 38.67, 2)

def heart_row_to_case(row: dict, idx: int) -> dict:
    age = int(float(row["age"]))
    sex = "male" if row["sex"] == "1" else "female"
    sbp = int(float(row["trestbps"]))
    chol_mmol = _chol_mgdl_to_mmol(float(row["chol_mgdl"]))
    fbs_high = row["fbs"] == "1"  # fasting blood sugar > 120 mg/dL
    target = int(float(row["target"])) > 0  # any non-zero = heart disease present

    text = f"""Patient: {age}-year-old {sex}.
Blood pressure: {sbp}/80 mmHg.
Total cholesterol: {chol_mmol} mmol/L (reference: <5.2 mmol/L).
Fasting blood sugar {'> 6.7 mmol/L (elevated)' if fbs_high else '< 6.7 mmol/L (normal)'}.
Resting HR during stress test: {row['thalach']} bpm.
Exercise-induced angina: {'yes' if row['exang'] == '1' else 'no'}.
"""
    return {
        "id": f"heart_{idx:03d}",
        "source": "UCI Heart Disease Dataset (Cleveland) — UCI ML Repository",
        "text": text,
        "ground_truth_heart_disease": target,
        "cholesterol_mmol": chol_mmol,
        "systolic_bp": sbp,
    }


def download_heart() -> list[dict]:
    print("Downloading UCI Heart Disease dataset…")
    with urllib.request.urlopen(HEART_URL, timeout=30) as resp:
        content = resp.read().decode()
    # Replace '?' missing values with '0'
    content = content.replace("?", "0")
    reader = csv.DictReader(io.StringIO(content), fieldnames=HEART_COLS)
    cases = []
    for i, row in enumerate(reader):
        if i >= MAX_CASES:
            break
        try:
            cases.append(heart_row_to_case(row, i))
        except (ValueError, ZeroDivisionError):
            continue
    return cases


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    success = True

    try:
        pima = download_pima()
        out = DATA_DIR / "diabetes_cases.json"
        out.write_text(json.dumps(pima, indent=2), encoding="utf-8")
        print(f"  ✓ {len(pima)} diabetes cases → {out}")
    except Exception as e:
        print(f"  ✗ Pima download failed: {e}", file=sys.stderr)
        success = False

    try:
        heart = download_heart()
        out = DATA_DIR / "heart_cases.json"
        out.write_text(json.dumps(heart, indent=2), encoding="utf-8")
        print(f"  ✓ {len(heart)} heart disease cases → {out}")
    except Exception as e:
        print(f"  ✗ Heart download failed: {e}", file=sys.stderr)
        success = False

    if success:
        print("\nDone. Run `python tests/evaluate.py` to score the model.")
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
