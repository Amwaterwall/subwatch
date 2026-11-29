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

