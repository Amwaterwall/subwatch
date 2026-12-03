"""
Simple West (2026) baseline detector for comparison.

Rules (from the blog post):
- Group by normalized merchant description
- Require at least two occurrences
- Monthly interval ~25-35 days OR yearly ~350-380 days
- Small amount tolerance
"""

import re
import pandas as pd


def _normalize(name: str) -> str:
    """Basic normalization similar to West's approach."""
    if not isinstance(name, str):
        return ""
    s = name.lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def detect_west_baseline(transactions: pd.DataFrame) -> list[dict]:
    """
    Minimal West-style detector.
    Returns list of dicts with merchant_normalized.
    """
    if transactions.empty:
        return []

    df = transactions.copy()
    df["merchant_norm"] = df["merchant"].apply(_normalize)
    df = df[df["merchant_norm"] != ""]

    candidates = []

    for merchant_norm, group in df.groupby("merchant_norm"):
        group = group.sort_values("date")
        if len(group) < 2:
            continue

        amounts = group["amount"]
        median_amount = float(amounts.median())
        if median_amount < 0.5:
            continue

        # Small amount tolerance (~10% or $1)
        close = group[
            (group["amount"] - median_amount).abs() <= max(median_amount * 0.10, 1.0)
        ]
        if len(close) < 2:
            continue

        dates = close["date"].sort_values()
        gaps = dates.diff().dt.days.dropna()
        if gaps.empty:
            continue

        median_gap = float(gaps.median())

        # Monthly or yearly window (West's rules)
        monthly = 25 <= median_gap <= 35
        yearly = 350 <= median_gap <= 380

        if monthly or yearly:
            candidates.append({
                "merchant_normalized": merchant_norm,
                "occurrences": len(close),
                "median_amount": median_amount,
                "median_gap_days": median_gap,
            })

    return candidates
