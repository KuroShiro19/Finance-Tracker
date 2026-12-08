import csv
from datetime import datetime
from pathlib import Path

import pandas as pd

from prices import check_symbol

CSV_COLUMNS = [
    "Symbol",
    "Side",
    "Status",
    "Filled/Total Qty",
    "Price/Avg Price",
    "Time-in-Force",
    "Placed Time",
    "Filled Time",
]
CSV_PATH = Path(__file__).with_name("transactions.csv")
ORDER_SIDES = {"BUY", "SELL"}


def _initialize_csv(path):
    if path.exists():
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(CSV_COLUMNS)


def read_transactions(path=CSV_PATH):
    path = Path(path)
    _initialize_csv(path)
    transactions = pd.read_csv(path, keep_default_na=False)
    if list(transactions.columns) != CSV_COLUMNS:
        raise ValueError(
            f"Expected order-history columns {CSV_COLUMNS}, "
            f"found {list(transactions.columns)}"
        )

    placed_time = transactions["Placed Time"].str.replace(
        r"\s+(?:EST|EDT)$", "", regex=True
    )
    transactions["_placed_time_sort"] = pd.to_datetime(
        placed_time, format="%Y/%m/%d %H:%M:%S", errors="raise"
    )
    return (
        transactions.sort_values("_placed_time_sort", kind="stable")
        .drop(columns="_placed_time_sort")
        .reset_index(drop=True)
    )


def add_transaction(date, symbol, side, quantity=0, price=0, path=CSV_PATH):
    symbol = check_symbol(symbol)
    side = side.upper()
    if side not in ORDER_SIDES:
        raise ValueError(f"Invalid order side: {side}")
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero")
    if price <= 0:
        raise ValueError("Price must be greater than zero")

    timestamp = datetime.strptime(str(date), "%Y-%m-%d").strftime(
        "%Y/%m/%d %H:%M:%S"
    )
    row = {
        "Symbol": symbol,
        "Side": side,
        "Status": "Filled",
        "Filled/Total Qty": f"{quantity:g}/{quantity:g}",
        "Price/Avg Price": f"@MARKET\n{price:g}",
        "Time-in-Force": "DAY",
        "Placed Time": timestamp,
        "Filled Time": timestamp,
    }
    _initialize_csv(Path(path))
    with Path(path).open("a", newline="", encoding="utf-8") as file:
        csv.DictWriter(file, fieldnames=CSV_COLUMNS).writerow(row)
