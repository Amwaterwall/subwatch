"""
Offline evaluation script for Subwatch.

Purpose
-------
This script measures how accurate the detector is on the sample data.
It is only used during development and for the course paper.
End users of the Streamlit app never run this file.

What it does
------------
1. Loads the sample transaction CSV.
2. Runs the existing detector on it.
3. Loads a hand-labeled ground-truth file that says which merchants
   are real subscriptions.
4. Compares the two lists and prints precision and recall.

How to run
----------
From the subwatch folder:
    python3 tests/evaluate.py

Requirements
------------
- The sample CSV and ground_truth.csv must be in tests/sample_data/ and tests/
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


# Paths relative to this file
SAMPLE_CSV = Path(__file__).parent / "sample_data" / "sample_transactions.csv"
GROUND_TRUTH_CSV = Path(__file__).parent / "ground_truth.csv"


def normalize_for_match(name: str) -> str:
    """Normalize so ground-truth labels can match the detector's merchant_normalized field.

    The detector already produces a cleaned name. We further simplify both sides
    so small differences (extra city words, numbers, etc.) do not cause false misses.
    """
    if not isinstance(name, str):
        return ""
    s = name.lower()
    # Keep only letters and spaces
    s = "".join(c if c.isalpha() or c.isspace() else " " for c in s)
    # Drop very short tokens that are usually city/state codes
    parts = [p for p in s.split() if len(p) > 2]
    return " ".join(parts)


def evaluate(min_occurrences: int = 2) -> None:
    """Run the detector on the sample data and compute precision / recall."""

    # ------------------------------------------------------------------
    # 1. Load sample transactions the same way the app does
    # ------------------------------------------------------------------
    print(f"Loading sample data from: {SAMPLE_CSV}")
    transactions = load_transactions(SAMPLE_CSV)
    print(f"  {len(transactions)} transactions loaded\n")

    # ------------------------------------------------------------------
    # 2. Run the detector
    # ------------------------------------------------------------------
    print("Running detector...")
    detected = detect_recurring(transactions, min_occurrences=min_occurrences)
    detected_names = {normalize_for_match(d["merchant_normalized"]) for d in detected}
    print(f"  Detector found {len(detected)} candidates\n")

    # ------------------------------------------------------------------
    # 3. Load ground truth
    # ------------------------------------------------------------------
    print(f"Loading ground truth from: {GROUND_TRUTH_CSV}")
    truth = pd.read_csv(GROUND_TRUTH_CSV)
    truth["norm"] = truth["merchant_normalized"].apply(normalize_for_match)

    true_positives_set = set(truth.loc[truth["is_subscription"] == 1, "norm"])
    true_negatives_set = set(truth.loc[truth["is_subscription"] == 0, "norm"])
    print(f"  {len(true_positives_set)} labeled true subscriptions")
    print(f"  {len(true_negatives_set)} labeled non-subscriptions\n")

    # ------------------------------------------------------------------
    # 4. Compare
    # ------------------------------------------------------------------
    # True positives: detector found it AND it is a real subscription
    tp = detected_names & true_positives_set

    # False positives: detector found it BUT it is NOT a real subscription
    fp = detected_names & true_negatives_set

    # False negatives: real subscription that the detector missed
    fn = true_positives_set - detected_names

    # ------------------------------------------------------------------
    # 5. Calculate precision and recall
    # ------------------------------------------------------------------
    precision = len(tp) / (len(tp) + len(fp)) if (len(tp) + len(fp)) > 0 else 0.0
    recall = len(tp) / (len(tp) + len(fn)) if (len(tp) + len(fn)) > 0 else 0.0

    # ------------------------------------------------------------------
    # 6. Print results
    # ------------------------------------------------------------------
    print("=" * 50)
    print("EVALUATION RESULTS")
    print("=" * 50)
    print(f"True positives  (correctly found): {len(tp)}")
    print(f"False positives (wrongly found):   {len(fp)}")
    print(f"False negatives (missed):          {len(fn)}")
    print()
    print(f"Precision: {precision:.1%}")
    print(f"Recall:    {recall:.1%}")
    print()

    if tp:
        print("Correctly detected:")
        for name in sorted(tp):
            print(f"  + {name}")
    if fp:
        print("\nFalse positives:")
        for name in sorted(fp):
            print(f"  - {name}")
    if fn:
        print("\nMissed (false negatives):")
        for name in sorted(fn):
            print(f"  ! {name}")

    print("\nNote: This evaluation is only for development.")
    print("It is not part of the Streamlit app that users run.")


if __name__ == "__main__":
    evaluate()
