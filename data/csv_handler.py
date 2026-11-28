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
    """Load and lightly clean a transaction CSV."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")

    df = pd.read_csv(path)
    df.columns = df.columns.str.strip().str.lower()

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Prefer merchant, fall back to description
    if "merchant" not in df.columns and "description" in df.columns:
        df["merchant"] = df["description"]

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df.dropna(subset=["date", "amount", "merchant"])

    # Treat negative amounts as expenses (common in bank exports)
    df["amount"] = df["amount"].abs()

    return df


def save_results(results: list[dict], output_path: str | Path) -> None:
    """Persist detection results to CSV."""
    if not results:
        return
    pd.DataFrame(results).to_csv(output_path, index=False)
