"""Application Layer

Orchestrates the use cases.
Calls the Data layer to load data and the Domain layer to run detection.
Keeps the User layer thin.
"""

from pathlib import Path
import pandas as pd

from data.csv_handler import load_transactions, load_transactions_from_buffer, save_results
from domain.detector import detect_recurring


class SubscriptionService:
    def detect_from_csv(
        self,
        csv_path: str | Path,
        min_occurrences: int = 3,
    ) -> list[dict]:
        transactions = load_transactions(csv_path)
        return detect_recurring(transactions, min_occurrences=min_occurrences)

    def detect_from_dataframe(
        self,
        transactions: pd.DataFrame,
        min_occurrences: int = 3,
    ) -> list[dict]:
        return detect_recurring(transactions, min_occurrences=min_occurrences)

    def detect_from_buffers(
        self,
        buffers: list,
        min_occurrences: int = 3,
    ) -> list[dict]:
        """Load multiple uploaded files, concatenate, then detect."""
        frames = []
        for buf in buffers:
            frames.append(load_transactions_from_buffer(buf))
        if not frames:
            return []
        combined = pd.concat(frames, ignore_index=True)
        return detect_recurring(combined, min_occurrences=min_occurrences)

    def save_results(self, results: list[dict], output_path: str | Path) -> None:
        save_results(results, output_path)
