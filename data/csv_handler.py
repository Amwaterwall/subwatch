"""Data Layer

Handles all external data concerns:
- Reading and validating the input CSV
- Normalizing column names
- Writing result files

No business logic lives here.
"""

from pathlib import Path
import pandas as pd


REQUIRED_COLUMNS = {"date", "amount"}
OPTIONAL_COLUMNS = {"description", "merchant", "category"}


def load_transactions(csv_path: str | Path) -> pd.DataFrame:
    """Load and lightly clean a transaction CSV from a file path."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")
    df = pd.read_csv(path, on_bad_lines="skip", encoding="utf-8-sig")
    return _clean_dataframe(df)


def load_transactions_from_buffer(buffer) -> pd.DataFrame:
    """Load and clean a transaction CSV from a file-like object (e.g. Streamlit upload)."""
    df = pd.read_csv(buffer, on_bad_lines="skip", encoding="utf-8-sig")
    return _clean_dataframe(df)


def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Shared cleaning logic for any DataFrame of transactions.

    Maps common bank column names to the internal names the rest of the
    pipeline expects: date, amount, merchant.
    """
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()

    # Map common date column names
    date_aliases = ["posted date", "transaction date", "trans date", "date posted", "posting date"]
    for alias in date_aliases:
        if alias in df.columns and "date" not in df.columns:
            df = df.rename(columns={alias: "date"})
            break

    # Map common merchant / description names
    merchant_aliases = ["payee", "description", "merchant", "name", "memo", "transaction description"]
    if "merchant" not in df.columns:
        for alias in merchant_aliases:
            if alias in df.columns:
                df["merchant"] = df[alias]
                break

    # Amount is usually already called "amount"
    if "amount" not in df.columns:
        # Some banks split debit/credit
        if "debit" in df.columns:
            df["amount"] = pd.to_numeric(df["debit"], errors="coerce").fillna(0)
        elif "credit" in df.columns:
            df["amount"] = -pd.to_numeric(df["credit"], errors="coerce").fillna(0)

    missing = {"date", "amount", "merchant"} - set(df.columns)
    if missing:
        raise ValueError(
            f"Could not find required columns after mapping. Missing: {missing}. "
            f"Found columns: {list(df.columns)}"
        )

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df.dropna(subset=["date", "amount", "merchant"])

    # Keep only expenses (negative or absolute value of charges)
    df["amount"] = df["amount"].abs()

    return df


def save_results(results: list[dict], output_path: str | Path) -> None:
    """Persist detection results to CSV."""
    if not results:
        return
    pd.DataFrame(results).to_csv(output_path, index=False)
