"""Domain Layer

Pure business logic for identifying recurring subscriptions.
No file I/O, no printing, no external dependencies beyond the standard library
and light data structures.

Input: list/DataFrame of cleaned transactions
Output: list of detected subscription candidates
"""

from collections import defaultdict
from datetime import timedelta
import pandas as pd


def detect_recurring(
    transactions: pd.DataFrame,
    min_occurrences: int = 3,
    amount_tolerance: float = 0.05,
) -> list[dict]:
    """
    Group charges by merchant and look for roughly similar amounts
    that appear on a roughly regular cadence.
    """
    candidates = []

    for merchant, group in transactions.groupby("merchant"):
        group = group.sort_values("date")
        if len(group) < min_occurrences:
            continue

        # Cluster by similar amount
        amounts = group["amount"].values
        median_amount = float(pd.Series(amounts).median())
        if median_amount < 1:
            continue

        close = group[
            (group["amount"] - median_amount).abs() <= median_amount * amount_tolerance
        ]
        if len(close) < min_occurrences:
            continue

        # Rough cadence check (days between charges)
        dates = close["date"].sort_values()
        gaps = dates.diff().dt.days.dropna()
        if gaps.empty:
            continue

        median_gap = gaps.median()
        # Accept monthly-ish (20–40 days) or annual-ish for now
        if not (20 <= median_gap <= 40 or 300 <= median_gap <= 400):
            continue

        candidates.append({
            "merchant": merchant,
            "typical_amount": round(median_amount, 2),
            "occurrences": int(len(close)),
            "median_days_between": int(median_gap),
            "last_seen": dates.max().strftime("%Y-%m-%d"),
            "confidence": "medium",  # placeholder; can be refined
        })

    return sorted(candidates, key=lambda x: x["typical_amount"], reverse=True)