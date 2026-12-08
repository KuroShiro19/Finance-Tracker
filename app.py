import streamlit as st
from db import read_transactions
from engine import compute_positions, add_market_value
from prices import latest_prices

st.title("My Portfolio")
tx = read_transactions()

if tx.empty:
    st.info("No orders yet. Add one below.")
else:
    pos = compute_positions(tx)
    if pos.empty:
        st.info("No open positions.")
    else:
        pos = add_market_value(pos, latest_prices(list(pos.index)))
        c1, c2, c3 = st.columns(3)
        c1.metric("Market value", f"{pos.market_value.sum():,.2f}")
        c2.metric("Unrealised P&L", f"{pos.unrealised_pnl.sum():,.2f}")
        c3.metric("Realised P&L", f"{pos.realised_pnl.sum():,.2f}")
        st.dataframe(pos.round(2))
        st.bar_chart(pos["weight_pct"])

with st.expander("Add filled order"):
    with st.form("tx"):
        d = st.date_input("Date")
        s = st.text_input("Symbol")
        side = st.selectbox("Side", ["BUY", "SELL"])
        q = st.number_input("Quantity", min_value=0.0)
        p = st.number_input("Price", min_value=0.0)
        if st.form_submit_button("Save"):
            from db import add_transaction
            try:
                add_transaction(str(d), s, side, q, p)
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()
