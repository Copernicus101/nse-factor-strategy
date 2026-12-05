"""Live paper-trading RACE: every strategy in strategies.py gets the same virtual capital
and the same start date. Decisions are made at the close; this file only buys at the start
and then marks to market.
  python strategy_race.py init       # once: each strategy buys its picks at the latest close
  python strategy_race.py update     # after 3:30 pm IST: official daily numbers + report
  python strategy_race.py rebalance  # last trading day of the month: re-pick every strategy
  python strategy_race.py snapshot   # optional: intraday mark-to-market (delayed Yahoo data)
"""
import json
import sys
from datetime import datetime, timezone, timedelta
import pandas as pd
import yfinance as yf
from config import COST, START_CAPITAL, RESULTS_DIR, DATA_START
from data import load_prices
from strategies import STRATEGIES
from factors import compute_factors
from data_checks import check_universe, check_latest_row
from audit_log import log_run, log_signals, log_positions

IST = timezone(timedelta(hours=5, minutes=30))
STATE = RESULTS_DIR / "race_state.json"
EQUITY = RESULTS_DIR / "race_equity.csv"
INTRADAY = RESULTS_DIR / "race_intraday.csv"
SUMMARY = RESULTS_DIR / "race_summary.csv"
TRADES = RESULTS_DIR / "race_trades.csv"
REPORTS = RESULTS_DIR / "reports"
REPORTS.mkdir(exist_ok=True)


def _latest():
    adj, close, divs, bench = load_prices(use_cache=False, start=DATA_START)
    return adj, close, divs, bench, adj.index[-1]


def _append(path, df):
    df.to_csv(path, mode="a", header=not path.exists(), index=False)


def _price(px, t, fallback):
    p = px.get(t)
    return fallback if p is None or pd.isna(p) else float(p)


def _value(s, px):
    return s["cash"] + sum(h["shares"] * _price(px, t, h["buy_price"])
                           for t, h in s["holdings"].items())


def _buy(picks, n, close, today, cash):
    alloc = cash / n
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
        sys.exit("Already initialised. Delete results/race_* files to restart.")
    adj, close, divs, bench, today = _latest()
    missing = check_universe(adj) + [f"{t} (no price on {today.date()})" for t in check_latest_row(adj)]
    if missing and "--force" not in sys.argv:
        sys.exit(f"Problem with the data: {', '.join(missing)}. Rerun later (it is often a temporary "
                 "download problem), or add --force to start with fewer stocks.")
    if compute_factors(adj, close, divs, today).empty:
        sys.exit(f"No eligible stocks on {today.date()}: the latest data looks incomplete. Rerun later.")
    state = {"start_date": str(today.date()),
             "nifty_base": float(bench.loc[:today].iloc[-1]), "strategies": {}}
    trades, decisions = [], {}
    for name, fn in STRATEGIES.items():
        picks, n = fn(adj, close, divs, today)
        decisions[name] = picks
        holdings, cash, tr = _buy(picks, n, close, today, START_CAPITAL)
        state["strategies"][name] = {"cash": cash, "holdings": holdings}
        trades += [{"strategy": name, **x} for x in tr]
        print(f"{name}: " + ", ".join(t.replace(".NS", "") for t in holdings))
    log_signals(adj, close, divs, today, decisions, "init")
    log_run("init", date=today.date(), tickers=adj.shape[1], missing=check_universe(adj))
    STATE.write_text(json.dumps(state, indent=2))
    _append(TRADES, pd.DataFrame(trades))
    update()


def update():
    state = json.loads(STATE.read_text())
    adj, close, divs, bench, today = _latest()
    px = close.ffill().iloc[-1]
    row = {"date": str(today.date())}
    for name, s in state["strategies"].items():
        row[name] = round(_value(s, px), 2)
    row["nifty50"] = round(START_CAPITAL * float(bench.iloc[-1]) / state["nifty_base"], 2)
    eq = pd.DataFrame([row])
    if EQUITY.exists():
        old = pd.read_csv(EQUITY)
        eq = pd.concat([old[old["date"] != row["date"]], eq])
    eq = eq.reset_index(drop=True)
    eq.to_csv(EQUITY, index=False)
    log_positions(state["strategies"], px, today)
    log_run("update", date=today.date(), prices=int(px.notna().sum()), missing=check_universe(adj))
    _report(state, eq, px, today)


def _report(state, eq, px, today):
    last = eq.iloc[-1]
    prev = eq.iloc[-2] if len(eq) > 1 else None
    nifty_since = float(last["nifty50"]) / START_CAPITAL - 1
    rows = []
    for name in list(state["strategies"]) + ["nifty50"]:
        v = float(last[name])
        since = v / START_CAPITAL - 1
        day = v / float(prev[name]) - 1 if prev is not None else since
        best = worst = ""
        if name != "nifty50":
            pnl = {t: _price(px, t, h["buy_price"]) / h["buy_price"] - 1
                   for t, h in state["strategies"][name]["holdings"].items()}
            if pnl:
                b, w = max(pnl, key=pnl.get), min(pnl, key=pnl.get)
                best = f"{b.replace('.NS', '')} {pnl[b] * 100:+.1f}%"
                worst = f"{w.replace('.NS', '')} {pnl[w] * 100:+.1f}%"
        rows.append({"strategy": name, "value": round(v), "day_%": round(day * 100, 2),
                     "since_start_%": round(since * 100, 2),
                     "vs_nifty_pp": round((since - nifty_since) * 100, 2),
                     "best_holding": best, "worst_holding": worst})
    df = pd.DataFrame(rows).sort_values("since_start_%", ascending=False)
    df.to_csv(SUMMARY, index=False)
    text = (f"Strategy race report: {today.date()} "
            f"({len(eq)} trading day(s) since {state['start_date']})\n\n"
            f"{df.to_string(index=False)}\n\n"
            "Note: a few weeks of data cannot show which strategy is better. "
            "Treat this as a log, not evidence.\n")
    (REPORTS / f"{today.date()}.txt").write_text(text, encoding="utf-8")
    print(text)


def rebalance():
    """Sell everything at the latest close and re-pick. Costs are charged on all trades,
    so this is slightly more conservative than the backtest, which charges only replaced slots."""
    state = json.loads(STATE.read_text())
    adj, close, divs, bench, today = _latest()
    px = close.ffill().iloc[-1]
    day, trades, decisions = str(today.date()), [], {}
    for name, fn in STRATEGIES.items():
        s = state["strategies"][name]
        cash = s["cash"]
        for t, h in s["holdings"].items():
            p = _price(px, t, h["buy_price"])
            cash += h["shares"] * p * (1 - COST)
            trades.append({"strategy": name, "date": day, "action": "SELL", "ticker": t,
                           "shares": h["shares"], "price": round(p, 2)})
        picks, n = fn(adj, close, divs, today)
        decisions[name] = picks
        holdings, cash, buys = _buy(picks, n, close, today, cash)
        s["cash"], s["holdings"] = cash, holdings
        trades += [{"strategy": name, **x} for x in buys]
    log_signals(adj, close, divs, today, decisions, "rebalance")
    log_run("rebalance", date=today.date(), tickers=adj.shape[1], missing=check_universe(adj))
    STATE.write_text(json.dumps(state, indent=2))
    _append(TRADES, pd.DataFrame(trades))
    update()


def intraday_prices(tickers):
    """Latest 5-minute close per ticker. Yahoo data for NSE is delayed and can have gaps."""
    df = yf.download(tickers, period="1d", interval="5m", auto_adjust=False,
                     progress=False, threads=False)
    return df["Close"].ffill().iloc[-1]


def snapshot():
    state = json.loads(STATE.read_text())
    tickers = sorted({t for s in state["strategies"].values() for t in s["holdings"]})
    px = intraday_prices(tickers)
    row = {"time": datetime.now(IST).strftime("%Y-%m-%d %H:%M")}
    for name, s in state["strategies"].items():
        row[name] = round(_value(s, px), 2)
    _append(INTRADAY, pd.DataFrame([row]))
    print(row["time"], {k: v for k, v in row.items() if k != "time"})


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"init": init, "update": update, "rebalance": rebalance, "snapshot": snapshot}.get(
        cmd, lambda: print(__doc__))()
