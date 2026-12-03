import csv
from pathlib import Path

import pandas as pd

from prices import check_symbol

CSV_COLUMNS = [
    "id",
    "date",
    "symbol",
    "type",
    "quantity",
    "price",
    "fees",
    "currency",
    "account",
    "notes",
]
CSV_PATH = Path(__file__).with_name("transactions.csv")
TRANSACTION_TYPES = {"BUY", "SELL", "DIVIDEND", "FEE", "DEPOSIT", "WITHDRAW"}


def _initialize_csv(path):
    if path.exists():
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(CSV_COLUMNS)


def read_transactions(path=CSV_PATH):
    path = Path(path)
    _initialize_csv(path)
    transactions = pd.read_csv(path, parse_dates=["date"], keep_default_na=False)
    for column in ("id", "quantity", "price", "fees"):
        transactions[column] = pd.to_numeric(transactions[column])
    return transactions.sort_values(["date", "id"]).reset_index(drop=True)


def add_transaction(date, symbol, type_, quantity=0, price=0, fees=0,
                    currency="USD", account="main", notes="", path=CSV_PATH):
    symbol = check_symbol(symbol)
    type_ = type_.upper()
    if type_ not in TRANSACTION_TYPES:
        raise ValueError(f"Invalid transaction type: {type_}")

    transactions = read_transactions(path)
    next_id = int(transactions["id"].max()) + 1 if not transactions.empty else 1
    row = {
        "id": next_id,
        "date": date,
        "symbol": symbol,
        "type": type_,
        "quantity": quantity,
        "price": price,
        "fees": fees,
        "currency": currency,
        "account": account,
        "notes": notes,
    }
    with Path(path).open("a", newline="", encoding="utf-8") as file:
        csv.DictWriter(file, fieldnames=CSV_COLUMNS).writerow(row)
