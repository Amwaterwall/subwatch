"""User Layer

Responsible for all interaction with the user:
- Parsing command-line arguments
- Displaying results in a readable format
- Handling basic input validation and help text

This layer is the Application layer and presents what comes back.
"""

import argparse
from tabulate import tabulate

from application.service import SubscriptionService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Subwatch: detect recurring subscriptions from a transaction CSV"
    )
    parser.add_argument("--csv", required=True, help="Path to bank transaction CSV")
    parser.add_argument("--min-occurrences", type=int, default=3,
                        help="Minimum times a charge must appear to be considered recurring")
    parser.add_argument("--output", help="Optional path to save results as CSV")
    return parser


def display_results(subscriptions: list[dict]) -> None:
    if not subscriptions:
        print("No likely subscriptions detected.")
        return

    print("\nLikely subscriptions:\n")
    print(tabulate(subscriptions, headers="keys", tablefmt="simple"))


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    service = SubscriptionService()
    results = service.detect_from_csv(
        csv_path=args.csv,
        min_occurrences=args.min_occurrences,
    )
    display_results(results)

    if args.output:
        service.save_results(results, args.output)
        print(f"\nSaved results to {args.output}")


if __name__ == "__main__":
    main()