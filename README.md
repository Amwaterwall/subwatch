# subwatch
A local tool that finds forgotten subscriptions in a bank CSV and reminds you before the next charge — with no bank login.

## Project structure

subwatch/
├── .gitignore
├── README.md
├── requirements.txt
├── main.py                  # CLI entry point
├── app.py                   # Streamlit web app (main UI)
│
├── user/                    # User layer
│   ├── __init__.py
│   └── cli.py               # Command-line interface
│
├── application/             # Application layer
│   ├── __init__.py
│   └── service.py           # Orchestrates detection & saving
│
├── domain/                  # Domain / business logic
│   ├── __init__.py
│   └── detector.py          # Subscription detection rules
│
├── data/                    # Data layer
│   ├── __init__.py
│   └── csv_handler.py       # CSV loading & cleaning
│
└── tests/                   # Evaluation & sample data
    ├── __init__.py
    ├── evaluate.py          # Precision / recall script
    ├── ground_truth.csv     # Hand-labeled merchants
    ├── sample_data/
    │   └── sample_transactions.csv
    ├── west_baseline.py


## Run

```
python3 -m venv venv
source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt

python main.py --csv path/to/transactions.csv
# example: python3 main.py --csv tests/sample_data/sample_transactions.csv
```


## Web app

pip install -r requirements.txt
streamlit run app.py


## Offline evaluation script for Subwatch.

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
