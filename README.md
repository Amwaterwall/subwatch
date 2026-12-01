# subwatch
A local tool that finds forgotten subscriptions in a bank CSV and reminds you before the next charge — with no bank login.

## Project structure

```
subwatch/
├── main.py                  # CLI entry point
├── app.py                   # Streamlit web app (new)
├── README.md
├── requirements.txt
├── .gitignore
├── __init__.py
├── user/                    # User layer (CLI)
│   ├── __init__.py
│   └── cli.py
├── application/             # Application layer
│   ├── __init__.py
│   └── service.py
├── domain/                  # Domain layer
│   ├── __init__.py
│   └── detector.py
├── data/                    # Data layer
│   ├── __init__.py
│   └── csv_handler.py
└── tests/
    └── __init__.py
```


## Run

```
python -m venv venv
source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt

python main.py --csv path/to/transactions.csv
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
