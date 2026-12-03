"""
Offline evaluation script for Subwatch vs West baseline.

Purpose
-------
This script measures how accurate the detectors are on the sample data.
It is only used during development and for the course paper.
End users of the Streamlit app never run this file.

What it does
------------
1. Loads the sample transaction CSV.
2. Runs both the Subwatch detector and the West baseline.
3. Loads a hand-labeled ground-truth file.
4. Compares both against the ground truth and prints precision and recall.

How to run
----------
From the subwatch folder:
    python tests/evaluate.py

Requirements
------------
- The sample CSV and ground_truth.csv must be present
- All project dependencies (pandas, etc.) must be installed
"""

from pathlib import Path
import sys

import pandas as pd

# Allow imports from the project root when this file is run directly
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data.csv_handler import load_transactions
from domain.detector import detect_recurring
from tests.west_baseline import detect_west_baseline


# Paths relative to this file
SAMPLE_CSV = Path(__file__).parent / "sample_data" / "sample_transactions.csv"
GROUND_TRUTH_CSV = Path(__file__).parent / "ground_truth.csv"


def normalize_for_match(name: str) -> str:
    """Normalize so ground-truth labels can match detector output."""
    if not isinstance(name, str):
        return ""
    s = name.lower()
    s = "".join(c if c.isalpha() or c.isspace() else " " for c in s)
    parts = [p for p in s.split() if len(p) > 2]
    return " ".join(parts)


def score(detected_names: set, true_pos: set, true_neg: set) -> dict:
    """Compute TP / FP / FN / precision / recall for one detector."""
    tp = detected_names & true_pos
    fp = detected_names & true_neg
    fn = true_pos - detected_names

    precision = len(tp) / (len(tp) + len(fp)) if (len(tp) + len(fp)) > 0 else 0.0
    recall = len(tp) / (len(tp) + len(fn)) if (len(tp) + len(fn)) > 0 else 0.0

    return {
        "tp": len(tp),
        "fp": len(fp),
        "fn": len(fn),
        "precision": precision,
        "recall": recall,
        "tp_names": sorted(tp),
        "fp_names": sorted(fp),
        "fn_names": sorted(fn),
    }


def evaluate() -> None:
    """Run both detectors and print a side-by-side comparison."""

    print(f"Loading sample data from: {SAMPLE_CSV}")
    transactions = load_transactions(SAMPLE_CSV)
    print(f"  {len(transactions)} transactions loaded\n")

    print(f"Loading ground truth from: {GROUND_TRUTH_CSV}")
    truth = pd.read_csv(GROUND_TRUTH_CSV)
    truth["norm"] = truth["merchant_normalized"].apply(normalize_for_match)

    true_pos = set(truth.loc[truth["is_subscription"] == 1, "norm"])
    true_neg = set(truth.loc[truth["is_subscription"] == 0, "norm"])
    print(f"  {len(true_pos)} labeled true subscriptions")
    print(f"  {len(true_neg)} labeled non-subscriptions\n")

    # Run both detectors
    print("Running West baseline...")
    west_raw = detect_west_baseline(transactions)
    west_names = {normalize_for_match(d["merchant_normalized"]) for d in west_raw}
    print(f"  Found {len(west_raw)} candidates\n")

    print("Running Subwatch detector...")
    sub_raw = detect_recurring(transactions)
    sub_names = {normalize_for_match(d["merchant_normalized"]) for d in sub_raw}
    print(f"  Found {len(sub_raw)} candidates\n")

    west = score(west_names, true_pos, true_neg)
    sub = score(sub_names, true_pos, true_neg)

    # Print comparison table
    print("=" * 60)
    print("COMPARISON RESULTS")
    print("=" * 60)
    print(f"{'Metric':<22} {'West':>12} {'Subwatch':>12}")
    print("-" * 60)
    print(f"{'True positives':<22} {west['tp']:>12} {sub['tp']:>12}")
    print(f"{'False positives':<22} {west['fp']:>12} {sub['fp']:>12}")
    print(f"{'False negatives':<22} {west['fn']:>12} {sub['fn']:>12}")
    print(f"{'Precision':<22} {west['precision']:>11.1%} {sub['precision']:>11.1%}")
    print(f"{'Recall':<22} {west['recall']:>11.1%} {sub['recall']:>11.1%}")
    print("=" * 60)

    print("\n--- West baseline ---")
    print(f"Correctly detected: {west['tp_names']}")
    print(f"False positives:    {west['fp_names']}")
    print(f"Missed:             {west['fn_names']}")

    print("\n--- Subwatch ---")
    print(f"Correctly detected: {sub['tp_names']}")
    print(f"False positives:    {sub['fp_names']}")
    print(f"Missed:             {sub['fn_names']}")


if __name__ == "__main__":
    evaluate()