"""Run:  streamlit run dashboard.py"""
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from config import RESULTS_DIR, UNIVERSE

st.set_page_config(page_title="NSE Factor Bot", layout="wide")
st.title("NSE Factor Strategy: Backtest and Paper Trading")
st.caption("Virtual money only. Not investment advice.")

tab1, tab2, tab3, tab4 = st.tabs(["Paper trading (live)", "10-year backtest", "TradingView chart", "Strategy race"])

with tab1:
    eq_file = RESULTS_DIR / "paper_equity.csv"
    if eq_file.exists():
        eq = pd.read_csv(eq_file, parse_dates=["date"]).set_index("date")
        c1, c2, c3 = st.columns(3)
        p, n = eq["portfolio"].iloc[-1], eq["nifty50"].iloc[-1]
        c1.metric("Portfolio", f"{p:,.0f}", f"{(p / eq['portfolio'].iloc[0] - 1) * 100:.2f}%")
        c2.metric("Nifty 50 (same start)", f"{n:,.0f}", f"{(n / eq['nifty50'].iloc[0] - 1) * 100:.2f}%")
        c3.metric("Beating Nifty by", f"{(p - n) / n * 100:.2f}%")
        st.line_chart(eq)
        pos = RESULTS_DIR / "paper_positions.csv"
        if pos.exists():
            st.subheader("Current positions")
            st.dataframe(pd.read_csv(pos), use_container_width=True)
        tr = RESULTS_DIR / "paper_trades.csv"
        if tr.exists():
            st.subheader("Trade log")
            st.dataframe(pd.read_csv(tr), use_container_width=True)
    else:
        st.info("No paper-trading data yet. Run: python paper_trade.py init")

with tab2:
    m = RESULTS_DIR / "backtest_metrics.csv"
    if m.exists():
        st.dataframe(pd.read_csv(m, index_col=0).round(3))
        st.line_chart(pd.read_csv(RESULTS_DIR / "backtest_equity.csv", index_col=0, parse_dates=True))
        st.markdown(
            "- **strategy**: top 10 by factor score, rebalanced monthly\n"
            "- **equal_weight_40**: all eligible stocks in the same list, equal weight. "
            "Strategy minus this = what the ranking adds\n"
            "- **nifty50_etf_tr**: Nifty 50 ETF including dividends (fair index comparison)\n"
            "- **nifty50_price**: Nifty 50 price index, no dividends (understates the index)")
        st.caption("Limitations: survivorship bias (universe picked today), no taxes, "
                   "0.1% cost on the strategy only, adjusted-close prices.")
        vm = RESULTS_DIR / "variants_metrics.csv"
        if vm.exists():
            st.subheader("All strategies (full metrics vs Nifty ETF)")
            st.dataframe(pd.read_csv(vm, index_col=0).round(3), use_container_width=True)
            vc = RESULTS_DIR / "variants_cost_sensitivity.csv"
            if vc.exists():
                st.subheader("CAGR by transaction cost")
                st.dataframe(pd.read_csv(vc, index_col=0).round(3), use_container_width=True)
    else:
        st.info("Run: python backtest.py")

with tab3:
    sym = st.selectbox("Stock", UNIVERSE)
    components.html(f"""
    <div class="tradingview-widget-container"><div id="tv"></div></div>
    <script src="https://s3.tradingview.com/tv.js"></script>
    <script>new TradingView.widget({{"width":"100%","height":520,"symbol":"NSE:{sym.replace('&','_').replace('-','_')}",
    "interval":"D","theme":"light","style":"1","container_id":"tv"}});</script>""", height=540)

with tab4:
    summ = RESULTS_DIR / "race_summary.csv"
    if summ.exists():
        st.subheader("Latest daily report")
        st.dataframe(pd.read_csv(summ), use_container_width=True)
        st.subheader("Official daily values")
        st.line_chart(pd.read_csv(RESULTS_DIR / "race_equity.csv", index_col="date"))
        intr = RESULTS_DIR / "race_intraday.csv"
        if intr.exists():
            st.subheader("Intraday snapshots (delayed data)")
            st.line_chart(pd.read_csv(intr, index_col="time"))
        st.caption("A few weeks cannot show which strategy is better. Treat this as a log.")
    else:
        st.info("Run: python strategy_race.py init")
