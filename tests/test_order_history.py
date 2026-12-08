import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from db import CSV_COLUMNS, add_transaction, read_transactions
from engine import compute_positions


class OrderHistoryTests(unittest.TestCase):
    def test_database_uses_order_history_headings_and_sorts_by_placed_time(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transactions.csv"
            rows = [
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "BUY",
                    "Status": "Filled",
                    "Filled/Total Qty": "1/1",
                    "Price/Avg Price": "@MARKET\n10",
                    "Time-in-Force": "DAY",
                    "Placed Time": "2026/12/02 10:00:00 EST",
                    "Filled Time": "2026/12/02 10:00:00 EST",
                },
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "BUY",
                    "Status": "Filled",
                    "Filled/Total Qty": "2/2",
                    "Price/Avg Price": "@MARKET\n12",
                    "Time-in-Force": "DAY",
                    "Placed Time": "2026/12/01 10:00:00 EST",
                    "Filled Time": "2026/12/01 10:00:00 EST",
                },
            ]
            with path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
                writer.writeheader()
                writer.writerows(rows)

            transactions = read_transactions(path)

            self.assertEqual(list(transactions.columns), CSV_COLUMNS)
            self.assertEqual(
                transactions["Placed Time"].tolist(),
                ["2026/12/01 10:00:00 EST", "2026/12/02 10:00:00 EST"],
            )

    def test_new_order_is_written_with_order_history_headings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "transactions.csv"
            with patch("db.check_symbol", side_effect=lambda symbol: symbol.upper()):
                add_transaction("2026-12-03", "abc", "buy", 1.5, 12.25, path=path)

            transactions = read_transactions(path)

            self.assertEqual(list(transactions.columns), CSV_COLUMNS)
            self.assertEqual(transactions.loc[0, "Symbol"], "ABC")
            self.assertEqual(transactions.loc[0, "Side"], "BUY")
            self.assertEqual(transactions.loc[0, "Filled/Total Qty"], "1.5/1.5")
            self.assertEqual(transactions.loc[0, "Price/Avg Price"], "@MARKET\n12.25")

    def test_positions_use_fills_and_ignore_cancelled_orders(self):
        transactions = pd.DataFrame(
            [
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "BUY",
                    "Status": "Filled",
                    "Filled/Total Qty": "2/2",
                    "Price/Avg Price": "@MARKET\n10",
                },
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "BUY",
                    "Status": "PartialFilled",
                    "Filled/Total Qty": "1/2",
                    "Price/Avg Price": "@MARKET\n12",
                },
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "SELL",
                    "Status": "Cancelled",
                    "Filled/Total Qty": "0/2",
                    "Price/Avg Price": "@12\n-",
                },
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "SELL",
                    "Status": "Filled",
                    "Filled/Total Qty": "1/1",
                    "Price/Avg Price": "@MARKET\n15",
                },
            ]
        )

        positions = compute_positions(transactions)

        self.assertAlmostEqual(positions.loc["ABC", "qty"], 2)
        self.assertAlmostEqual(positions.loc["ABC", "cost"], 64 / 3)
        self.assertAlmostEqual(positions.loc["ABC", "realised_pnl"], 13 / 3)

    def test_fully_sold_symbol_is_removed_despite_float_rounding(self):
        transactions = pd.DataFrame(
            [
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "BUY",
                    "Status": "Filled",
                    "Filled/Total Qty": "0.1/0.1",
                    "Price/Avg Price": "@MARKET\n10",
                },
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "BUY",
                    "Status": "Filled",
                    "Filled/Total Qty": "0.2/0.2",
                    "Price/Avg Price": "@MARKET\n10",
                },
                {
                    "Symbol": "ABC\nExample Corp",
                    "Side": "SELL",
                    "Status": "Filled",
                    "Filled/Total Qty": "0.3/0.3",
                    "Price/Avg Price": "@MARKET\n10",
                },
            ]
        )

        positions = compute_positions(transactions)

        self.assertNotIn("ABC", positions.index)


if __name__ == "__main__":
    unittest.main()
