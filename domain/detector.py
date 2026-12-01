"""Domain Layer

Pure business logic for identifying recurring subscriptions.
No file I/O, no printing, no external dependencies beyond the standard library
and light data structures.

Input: DataFrame of cleaned transactions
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
    "norton", "microsoft 365", "xbox", "planet fitness",
}

# Patterns that are almost never subscriptions
EXCLUDE_KEYWORDS = {
    "credit", "reward", "rewards", "refund", "return",
    "payment from", "payment to", "transfer",
    "pay in 4", "payin4", "pypl payin4", "installment",
    "statement credit", "cash rewards", "cashback",
    "atm", "withdrawal", "deposit",
}


# Common US city / state tokens to drop during normalization
_CITY_STATE_TOKENS = {
    "seattle", "wa", "washington", "new", "york", "ny", "ca", "california",
    "boston", "ma", "massachusetts", "quincy", "brighton", "cambridge",
    "los", "gatos", "san", "bruno", "francisco", "jose", "cupertino",
    "redmond", "tempe", "az", "arizona", "bentonville", "ar", "arkansas",
}


def _normalize_merchant(name: str) -> str:
    """Normalize merchant names so 'AMAZON PRIME*AT86X9G83 SEATTLE WA' becomes 'amazon prime'.

    Steps:
    - lowercase
    - remove reference codes and punctuation
    - drop short numeric tokens
    - drop common city/state words
    """
    if not isinstance(name, str):
        return ""
    s = name.lower()
    s = re.sub(r"\*+[a-z0-9]+", " ", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()

    parts = s.split()
    # Drop short trailing numeric codes
    if len(parts) > 1 and len(parts[-1]) <= 3 and parts[-1].isdigit():
        parts = parts[:-1]
    # Drop city/state tokens
    parts = [p for p in parts if p not in _CITY_STATE_TOKENS and not (len(p) <= 2 and p.isalpha())]
    return " ".join(parts)


def _is_known_subscription(merchant: str) -> bool:
    m = merchant.lower()
    return any(kw in m for kw in KNOWN_SUBSCRIPTION_KEYWORDS)


def _should_exclude(merchant: str) -> bool:
    m = merchant.lower()
    return any(kw in m for kw in EXCLUDE_KEYWORDS)


def detect_recurring(
    transactions: pd.DataFrame,
    min_occurrences: int = 2,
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
        # Skip credits, rewards, installment plans, transfers, etc.
        if _should_exclude(merchant_norm):
            continue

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

        # 3. Cadence-based (weekly, monthly, annual)
        weekly = 5 <= median_gap <= 9 and n >= 4
        monthly = 20 <= median_gap <= 40 and n >= 2
        annual = 300 <= median_gap <= 400 and n >= 2
        cadence_ok = weekly or monthly or annual
        relaxed = n >= 2 and cadence_ok

        if not (same_amount_recurring or known_recurring or relaxed):
            continue

        # Label the cadence for display
        if weekly:
            cadence_label = "weekly"
        elif annual:
            cadence_label = "annual"
        elif monthly:
            cadence_label = "monthly"
        else:
            cadence_label = "irregular"

        # Confidence
        if same_amount_recurring and is_known:
            confidence = "high"
        elif same_amount_recurring and months_spanned >= 3:
            confidence = "high"
        elif is_known and n >= 3:
            confidence = "high"
        elif is_known or same_amount_recurring:
            confidence = "medium"
        else:
            confidence = "low"

        # Use the original (most frequent) merchant string for display
        display_name = close["merchant"].mode().iloc[0] if not close["merchant"].mode().empty else merchant_norm

        last_seen_date = dates.max()
        last_seen_str = last_seen_date.strftime("%Y-%m-%d")

        # Next-charge prediction and cancel-by date
        next_charge = None
        cancel_by = None
        if median_gap and median_gap > 0:
            next_charge_date = last_seen_date + pd.Timedelta(days=int(median_gap))
            next_charge = next_charge_date.strftime("%Y-%m-%d")
            # Cancel-by = 3 days before next charge (common grace window)
            cancel_by_date = next_charge_date - pd.Timedelta(days=3)
            cancel_by = cancel_by_date.strftime("%Y-%m-%d")

        candidates.append({
            "merchant": display_name,
            "merchant_normalized": merchant_norm,
            "typical_amount": round(median_amount, 2),
            "occurrences": int(n),
            "months_seen": int(months_spanned),
            "median_days_between": int(median_gap) if median_gap else None,
            "cadence": cadence_label,
            "last_seen": last_seen_str,
            "next_charge": next_charge,
            "cancel_by": cancel_by,
            "confidence": confidence,
            "known_service": is_known,
        })

    # Sort by confidence then amount
    order = {"high": 0, "medium": 1, "low": 2}
    candidates.sort(key=lambda x: (order.get(x["confidence"], 3), -x["typical_amount"]))
    return candidates
