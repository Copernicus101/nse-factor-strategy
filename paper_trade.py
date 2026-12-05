"""Virtual-money forward test.
  python paper_trade.py init     # once: buys the top-ranked stocks with virtual cash
  python paper_trade.py update   # every day after 3:30 pm IST: marks portfolio to market
  python paper_trade.py rebalance  # optional: re-pick the top stocks (use monthly at most)
"""
import json
import sys
import pandas as pd
from config import TOP_N, COST, START_CAPITAL, RESULTS_DIR, DATA_START
from data import load_prices
from factors import compute_factors, score_stocks
from data_checks import check_universe, check_latest_row
from audit_log import log_run, log_signals, log_positions

STATE = RESULTS_DIR / "paper_state.json"
TRADES = RESULTS_DIR / "paper_trades.csv"
EQUITY = RESULTS_DIR / "paper_equity.csv"
POSITIONS = RESULTS_DIR / "paper_positions.csv"


def _latest():
    adj, close, divs, bench = load_prices(use_cache=False, start=DATA_START)
    return adj, close, divs, bench, adj.index[-1]


def _log_trades(rows):
    df = pd.DataFrame(rows)
    df.to_csv(TRADES, mode="a", header=not TRADES.exists(), index=False)


def _buy_top(adj, close, divs, today, cash):
    ranked = score_stocks(compute_factors(adj, close, divs, today))
    picks = list(ranked.head(TOP_N).index)
    alloc = cash / len(picks)
    holdings, trades = {}, []
    for t in picks:
        px = float(close.loc[today, t])
        shares = int(alloc / (px * (1 + COST)))
        if shares == 0:
            continue
        cash -= shares * px * (1 + COST)
        holdings[t] = {"shares": shares, "buy_price": px}
        trades.append({"date": str(today.date()), "action": "BUY", "ticker": t,
                       "shares": shares, "price": round(px, 2)})
    return holdings, cash, trades


def init():
    if STATE.exists():
        sys.exit("Already initialised. Delete results/paper_* files to restart.")
    adj, close, divs, bench, today = _latest()
    missing = check_universe(adj) + [f"{t} (no price on {today.date()})" for t in check_latest_row(adj)]
    if missing and "--force" not in sys.argv:
        sys.exit(f"Problem with the data: {', '.join(missing)}. Rerun later (it is often a temporary "
                 "download problem), or add --force to start with fewer stocks.")
    if compute_factors(adj, close, divs, today).empty:
        sys.exit(f"No eligible stocks on {today.date()}: the latest data looks incomplete. Rerun later.")
    holdings, cash, trades = _buy_top(adj, close, divs, today, START_CAPITAL)
    state = {"start_date": str(today.date()), "cash": cash, "holdings": holdings,
             "nifty_base": float(bench.loc[:today].iloc[-1])}
    STATE.write_text(json.dumps(state, indent=2))
    _log_trades(trades)
    log_signals(adj, close, divs, today, {"paper_main": list(holdings)}, "paper_init")
    log_run("paper_init", date=today.date(), tickers=adj.shape[1], missing=check_universe(adj))
    print("Bought:", ", ".join(holdings))
    update()


def update():
    state = json.loads(STATE.read_text())
    adj, close, divs, bench, today = _latest()
    value, pos = state["cash"], []
    for t, h in state["holdings"].items():
        px = float(close[t].dropna().iloc[-1])
        value += h["shares"] * px
        pos.append({"ticker": t, "shares": h["shares"], "buy_price": round(h["buy_price"], 2),
                    "last_price": round(px, 2),
                    "pnl_pct": round((px / h["buy_price"] - 1) * 100, 2)})
    pd.DataFrame(pos).to_csv(POSITIONS, index=False)
    log_positions({"paper_main": state}, close.ffill().iloc[-1], today)
    log_run("paper_update", date=today.date(), missing=check_universe(adj))

    nifty = START_CAPITAL * float(bench.iloc[-1]) / state["nifty_base"]
    row = pd.DataFrame([{"date": str(today.date()), "portfolio": round(value, 2),
                         "nifty50": round(nifty, 2)}])
    if EQUITY.exists():
        old = pd.read_csv(EQUITY)
        old = old[old["date"] != row.loc[0, "date"]]   # no duplicate days
        row = pd.concat([old, row])
    row.to_csv(EQUITY, index=False)
    print(f"{today.date()}  portfolio: {value:,.0f}   nifty-equivalent: {nifty:,.0f}")


def rebalance():
    state = json.loads(STATE.read_text())
    adj, close, divs, bench, today = _latest()
    cash, trades = state["cash"], []
    for t, h in state["holdings"].items():          # sell everything at close
        px = float(close[t].dropna().iloc[-1])
        cash += h["shares"] * px * (1 - COST)
        trades.append({"date": str(today.date()), "action": "SELL", "ticker": t,
                       "shares": h["shares"], "price": round(px, 2)})
    holdings, cash, buys = _buy_top(adj, close, divs, today, cash)
    state.update({"cash": cash, "holdings": holdings})
    STATE.write_text(json.dumps(state, indent=2))
    _log_trades(trades + buys)
    update()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"init": init, "update": update, "rebalance": rebalance}.get(
        cmd, lambda: print(__doc__))()
