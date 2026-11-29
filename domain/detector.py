"""Domain Layer

Pure business logic for identifying recurring subscriptions.
No file I/O, no printing, no external dependencies beyond the standard library
and light data structures.

Input: list/DataFrame of cleaned transactions
Output: list of detected subscription candidates
"""

import re
import pandas as pd


# Common subscription / recurring service keywords (normalized)
KNOWN_SUBSCRIPTION_KEYWORDS = {
    "netflix", "spotify", "hulu", "disney", "prime", "amazon prime",
    "youtube", "apple", "icloud", "google", "youtube premium",
    "adobe", "microsoft", "office 365", "dropbox", "slack",
    "github", "notion", "figma", "zoom", "audible",
    "patreon", "substack", "medium", "nytimes", "washington post",
    "chatgpt", "openai", "claude", "anthropic",
    "gym", "planet fitness", "equinox",
    "verizon", "at&t", "t-mobile", "comcast", "xfinity",
    "netflix.com", "spotify.com",
}


def _normalize_merchant(name: str) -> str:
    """Normalize merchant names so 'AMAZON PRIME*AT86X9G83' becomes 'amazon prime'."""
    if not isinstance(name, str):
        return ""
    s = name.lower()
    # Remove reference codes, asterisks, and trailing numbers
    s = re.sub(r"\*+[a-z0-9]+", " ", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # Drop very short trailing tokens that look like codes
    parts = s.split()
    if len(parts) > 1 and len(parts[-1]) <= 3 and parts[-1].isdigit():
        parts = parts[:-1]
    return " ".join(parts)


def _is_known_subscription(merchant: str) -> bool:
    m = merchant.lower()
    return any(kw in m for kw in KNOWN_SUBSCRIPTION_KEYWORDS)


def detect_recurring(
    transactions: pd.DataFrame,
    min_occurrences: int = 3,
    amount_tolerance: float = 0.05,
) -> list[dict]:
    """
    Detect likely subscriptions.

    Strong signals:
    - Same (normalized) merchant + nearly identical amount appearing across months
    - Known subscription merchant names
    """
    if transactions.empty:
        return []

    df = transactions.copy()
    df["merchant_norm"] = df["merchant"].apply(_normalize_merchant)
    df = df[df["merchant_norm"] != ""]

    candidates = []

    for merchant_norm, group in df.groupby("merchant_norm"):
        group = group.sort_values("date")

        # Cluster by similar amount
        amounts = group["amount"]
        median_amount = float(amounts.median())
        if median_amount < 0.5:
            continue

        close = group[
            (group["amount"] - median_amount).abs() <= max(median_amount * amount_tolerance, 0.50)
        ]

        n = len(close)
        if n < 2:
            continue

        dates = close["date"].sort_values()
        gaps = dates.diff().dt.days.dropna()
        median_gap = float(gaps.median()) if not gaps.empty else 0

        is_known = _is_known_subscription(merchant_norm)

        # Decision rules
        # 1. Same amount + same merchant in multiple months → high confidence
        months_spanned = dates.dt.to_period("M").nunique()
        same_amount_recurring = n >= min_occurrences and months_spanned >= 2

        # 2. Known subscription merchant with at least 2 hits
        known_recurring = is_known and n >= 2

        # 3. Relaxed: at least 2 occurrences with monthly-ish cadence
        cadence_ok = (20 <= median_gap <= 40) or (300 <= median_gap <= 400)
        relaxed = n >= 2 and cadence_ok

        if not (same_amount_recurring or known_recurring or relaxed):
            continue

        # Confidence
        if same_amount_recurring and is_known:
            confidence = "high"
        elif same_amount_recurring or (is_known and n >= 3):
            confidence = "high"
        elif is_known or same_amount_recurring:
            confidence = "medium"
        else:
            confidence = "low"

        # Use the original (most frequent) merchant string for display
        display_name = close["merchant"].mode().iloc[0] if not close["merchant"].mode().empty else merchant_norm

        candidates.append({
            "merchant": display_name,
            "merchant_normalized": merchant_norm,
            "typical_amount": round(median_amount, 2),
            "occurrences": int(n),
            "months_seen": int(months_spanned),
            "median_days_between": int(median_gap) if median_gap else None,
            "last_seen": dates.max().strftime("%Y-%m-%d"),
            "confidence": confidence,
            "known_service": is_known,
        })

    # Sort by confidence then amount
    order = {"high": 0, "medium": 1, "low": 2}
    candidates.sort(key=lambda x: (order.get(x["confidence"], 3), -x["typical_amount"]))
    return candidates