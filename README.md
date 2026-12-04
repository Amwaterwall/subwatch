# Subwatch

Subwatch is a local-first Python application that identifies recurring subscription payments from bank statement CSV files. It helps users review recurring expenses, keep a subscription watchlist, and estimate upcoming payment dates without connecting to a bank account.

The project was developed as a graduate course project to explore rule-based subscription detection, financial data processing, and local data storage.

## Features

- Import one or more bank statement CSV files through a Streamlit web interface.
- Detect potential subscriptions using merchant names, payment amounts, and billing intervals.
- Review, accept, reject, or merge suggested subscriptions.
- Manually add subscriptions missed by the detector.
- Estimate the next payment date and suggest a cancellation reminder date.
- Save a confirmed watchlist locally and export it as CSV or an iCalendar (`.ics`) file.
- Run offline experiments comparing Subwatch with a West-style baseline detector.

## Getting started

### Requirements

- Python 3.10 or newer
- Dependencies listed in `requirements.txt`

Open a terminal in the `subwatch/` project directory. Create a virtual environment:

```bash
python3 -m venv venv
```

Activate it on macOS or Linux:

```bash
source venv/bin/activate
```

On Windows (PowerShell):

```powershell
.\venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

### Run the Streamlit web application

The web application is the main interface for Subwatch. From the project root (the folder containing `app.py`), activate the virtual environment and install the dependencies as described above. Then run:

```bash
streamlit run app.py
```

If the `streamlit` command is not found, try:

```bash
python -m streamlit run app.py
```

Streamlit normally opens the application in your browser automatically. If it does not, open [http://localhost:8501](http://localhost:8501), or use the local URL printed in the terminal. Keep the terminal running while using the application.

1. Upload one or more CSV statements. To try the application, use `tests/sample_data/sample_transactions.csv`.
2. Adjust the minimum occurrence setting if needed. Some detection rules can still accept candidates below this setting.
3. Review the suggested subscriptions and accept, reject, or merge them.
4. Review the confirmed watchlist and download it as CSV or an iCalendar file.

The calendar export contains suggested cancellation dates. Import it into a calendar application to use its reminder features; Subwatch does not send notifications itself.

To stop the web application, press `Ctrl+C` in the terminal.

### Run the command-line interface

```bash
python main.py --csv path/to/transactions.csv
```

Example using the included sample data:

```bash
python main.py --csv tests/sample_data/sample_transactions.csv
```


## Screenshots

### CSV Upload

Upload bank statements and configure detection settings.

![CSV Upload](screenshots/upload.png)

### Subscription Detection

Review detected subscriptions and their confidence levels.

![Subscription Detection](screenshots/detection.png)

### Subscription Watchlist

View confirmed subscriptions and estimated renewal dates.

![Subscription Watchlist](screenshots/watchlist.png)

## Input CSV format

The CSV handler expects a transaction date, an amount, and a merchant name or description. For example:

```csv
date,amount,merchant
2026-01-05,15.99,Example Streaming
2026-02-05,15.99,Example Streaming
2026-03-05,15.99,Example Streaming
```

These rows are illustrative, not experimental data.

The loader supports common column names such as `transaction date`, `posted date`, `payee`, and `description`. It converts dates and amounts to a consistent format and drops rows with missing or invalid required values. Amounts are converted to absolute values, so the sign alone does not distinguish expenses from refunds or credits.

## How subscription detection works

Subwatch uses a rule-based detector rather than a trained machine learning model.

1. Normalize merchant names by removing selected reference codes, punctuation, and location tokens.
2. Group transactions by normalized merchant name.
3. Filter payments using the median amount and a default tolerance of 5% or $0.50, whichever is larger.
4. Look for similar payments across calendar months, known subscription merchants, or recurring billing intervals.
5. Assign a rule-based confidence level and estimate the next payment date from the median interval between payments.

The supported interval ranges are 5–9 days for weekly payments, 20–40 days for monthly payments, and 300–400 days for annual payments. The weekly rule requires at least four similar payments; monthly and annual rules require at least two. Candidates may also be accepted by other detection rules and labeled irregular.

The suggested cancellation date is three days before the estimated next payment. It is not based on the merchant's actual cancellation policy.

## Project structure

```text
subwatch/
├── .gitignore
├── README.md
├── requirements.txt
├── main.py                       # CLI entry point
├── app.py                        # Streamlit web interface
├── user/                         # User layer
│   ├── __init__.py
│   └── cli.py
├── application/                  # Application layer
│   ├── __init__.py
│   └── service.py
├── domain/                       # Detection logic
│   ├── __init__.py
│   └── detector.py
├── data/                         # CSV loading and cleaning
│   ├── __init__.py
│   └── csv_handler.py
└── tests/                        # Offline research experiments
    ├── __init__.py
    ├── evaluate.py               # Original evaluation
    ├── evaluate_corrected.py     # Corrected evaluation and amount tolerance
    ├── history_sensitivity.py    # Transaction history experiment
    ├── west_baseline.py          # Comparison detector
    ├── ground_truth.csv          # Hand-labeled merchant identities
    └── sample_data/
        └── sample_transactions.csv
```

The user layer provides the web and command-line interfaces. The application layer coordinates CSV loading and detection through `SubscriptionService`. The domain layer contains the detection rules, while the data layer handles CSV input and output. The evaluation scripts are separate from the application and are not required for normal use.

## Research evaluation

Run the following commands from the project root with the virtual environment activated. The experiments use the included sample transactions and hand-labeled ground truth. Both detectors receive the same cleaned input data.

### 1. Original evaluation

```bash
python tests/evaluate.py
```

This script compares Subwatch with the West-style baseline using exact merchant-name matching after normalization. It reports true positives, false positives, false negatives, precision, and recall.

The original scoring method can miss correct matches when merchant names differ and excludes unmatched predictions from its false-positive count. It is retained to reproduce the original research results, not as the primary evaluation.

If you have renamed this script to `evaluate_original.py`, run `python tests/evaluate_original.py` instead.

### 2. Corrected evaluation and amount tolerance sensitivity

```bash
python tests/evaluate_corrected.py
```

The corrected evaluation uses an explicit merchant-alias mapping to match predictions from both detectors against the same ground-truth identities. It includes unmatched predictions in the precision denominator and reports them separately.

The script prints three tables:

- Detector comparison: candidate counts, classification counts, precision, recall, and F1 score.
- Amount tolerance sensitivity: results at 1%, 3%, 5%, 10%, 15%, and 20% tolerance.
- Error analysis: missed subscriptions, false positives, and unmatched predictions.

Use this script for the main comparison in the research paper. The alias mapping was developed after reviewing the sample and should not be treated as independent validation on new bank statements.

### 3. Transaction history sensitivity

```bash
python tests/history_sensitivity.py
```

This experiment compares both detectors using the most recent 1, 3, 6, 9, and 12 calendar months of transactions, as well as the full dataset. All windows share the latest transaction date as their endpoint.

It reports transaction counts, observable subscriptions, subscriptions with repeated payments, precision, recall, and F1 score. Recall is calculated against both the full positive ground-truth set and the subscriptions with at least one payment in each window.

The script imports scoring and table formatting from `evaluate_corrected.py`, so keep both files in `tests/`.

## Privacy and limitations

- When run locally, the application processes uploaded statements on the local machine without requiring bank credentials or a bank API.
- The confirmed watchlist is stored in `watchlist.json` without encryption. Keep personal statements, watchlists, and exports out of public repositories.
- The detector generally requires at least two similar payments, so subscriptions with only one observed charge may be missed.
- Repeated purchases can be mistaken for subscriptions, and variable payment amounts can reduce detection accuracy.
- The spending summary adds typical payment amounts without adjusting for different billing frequencies. It should not be interpreted as verified monthly spending or actual savings.
- Predicted renewal and cancellation dates are estimates. Subwatch does not cancel subscriptions automatically.
- The research experiments use a small sample dataset and sample-specific merchant mappings. Results may differ on statements from other banks.

## Reference

The comparison detector in `tests/west_baseline.py` is a simplified implementation inspired by Alan West's *How to Detect Subscription Creep by Parsing Your Bank Statements with Python* (2026), as cited in the project paper. It is not presented as the author's original code.
