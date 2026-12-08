import pandas as pd

POSITION_EPSILON = 1e-9


def _filled_quantity(value):
    try:
        return float(value.split("/", 1)[0].strip())
    except (AttributeError, ValueError) as error:
        raise ValueError(f"Invalid Filled/Total Qty value: {value!r}") from error


def _average_price(value):
    try:
        return float(value.splitlines()[-1].strip())
    except (IndexError, ValueError) as error:
        raise ValueError(f"Invalid Price/Avg Price value: {value!r}") from error


def compute_positions(tx):
    positions, realised = {}, {}
    for _, row in tx.iterrows():
        if row["Status"] not in ("Filled", "PartialFilled"):
            continue
        if row["Side"] not in ("BUY", "SELL"):
            continue

        symbol = row["Symbol"].splitlines()[0].strip()
        quantity = _filled_quantity(row["Filled/Total Qty"])
        if quantity <= 0:
            continue
        price = _average_price(row["Price/Avg Price"])
        position = positions.setdefault(symbol, {"qty": 0.0, "cost": 0.0})
        realised.setdefault(symbol, 0.0)
        if row["Side"] == "BUY":
            position["qty"] += quantity
            position["cost"] += quantity * price
        else:
            average_cost = (
                position["cost"] / position["qty"] if position["qty"] else 0
            )
            realised[symbol] += quantity * (price - average_cost)
            position["qty"] -= quantity
            position["cost"] -= average_cost * quantity
            if abs(position["qty"]) <= POSITION_EPSILON:
                position["qty"] = 0.0
                position["cost"] = 0.0

    df = pd.DataFrame.from_dict(
        positions, orient="index", columns=["qty", "cost"]
    )
    df["avg_cost"] = df["cost"] / df["qty"].replace(0, float("nan"))
    df["realised_pnl"] = pd.Series(realised, dtype="float64")
    return df[df["qty"] > 0]
# computes the current positions based on the transactions, calculating quantity, cost, average cost, and realised P&L for each symbol.

def add_market_value(pos, prices):
    pos = pos.copy()
    pos["price"] = prices.reindex(pos.index)
    pos["market_value"] = pos["qty"] * pos["price"]
    pos["unrealised_pnl"] = pos["market_value"] - pos["cost"]
    pos["return_pct"] = pos["unrealised_pnl"] / pos["cost"] * 100
    pos["weight_pct"] = pos["market_value"] / pos["market_value"].sum() * 100
    return pos
# adds market value, unrealised P&L, return percentage, and weight percentage to the positions DataFrame based on the latest prices.