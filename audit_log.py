"""Append-only audit logs for the live test. Read-only: never changes a trading decision.
Each function catches its own errors, so a logging problem can never stop trading.
Files (in results/logs/):
  signals/<date>_<event>.csv  full ranking at every decision date, with each strategy's inputs
  positions_log.csv           daily snapshot of every holding, weight and cash
  run_log.jsonl               one line per run: time, event, data status
Trades and portfolio values are already logged in race_trades.csv / race_equity.csv
(and paper_trades.csv / paper_equity.csv for the main strategy).
"""
import json
from datetime import datetime, timezone, timedelta
import pandas as pd
from config import RESULTS_DIR
from factors import compute_factors, score_stocks

IST = timezone(timedelta(hours=5, minutes=30))
LOG_DIR = RESULTS_DIR / "logs"
SIGNAL_DIR = LOG_DIR / "signals"
SIGNAL_DIR.mkdir(parents=True, exist_ok=True)


def log_run(event, **details):
    try:
        row = {"time_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S"), "event": event,
               **{k: str(v) for k, v in details.items()}}
        with open(LOG_DIR / "run_log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception as e:
        print("audit log (run) failed:", e)


def log_signals(adj, close, divs, day, decisions, event):
    """decisions = {strategy_name: [picked tickers]}. Saves every eligible stock with all
    strategy inputs (factors, score, rank, 200-day flag, 1-month return) and who picked it."""
    try:
        f = score_stocks(compute_factors(adj, close, divs, day))
        a = adj.loc[:day]
        f["rank"] = range(1, len(f) + 1)
        f["above_200dma"] = (a.iloc[-1] > a.iloc[-200:].mean())[f.index]
        f["ret_1m"] = (a.iloc[-1] / a.iloc[-22] - 1)[f.index]
        f["picked_by"] = [",".join(n for n, p in decisions.items() if t in p) for t in f.index]
        f.index.name = "ticker"
        f.round(6).to_csv(SIGNAL_DIR / f"{day.date()}_{event}.csv")
    except Exception as e:
        print("audit log (signals) failed:", e)


def log_positions(states, px, day):
    """states = {name: {"cash": .., "holdings": {ticker: {"shares", "buy_price"}}}}"""
    try:
        d, rows = str(day.date()), []
        for name, s in states.items():
            held = {}
            for t, h in s["holdings"].items():
                p = px.get(t)
                p = h["buy_price"] if p is None or pd.isna(p) else float(p)
                held[t] = (h["shares"], h["buy_price"], p)
            total = s["cash"] + sum(sh * p for sh, _, p in held.values())
            for t, (sh, bp, p) in held.items():
                rows.append({"date": d, "strategy": name, "ticker": t, "shares": sh,
                             "buy_price": round(bp, 2), "price": round(p, 2),
                             "value": round(sh * p, 2), "weight": round(sh * p / total, 4)})
            rows.append({"date": d, "strategy": name, "ticker": "CASH", "shares": "",
                         "buy_price": "", "price": "", "value": round(s["cash"], 2),
                         "weight": round(s["cash"] / total, 4)})
        path = LOG_DIR / "positions_log.csv"
        df = pd.DataFrame(rows)
        if path.exists():
            old = pd.read_csv(path)
            same = (old["date"] == d) & old["strategy"].isin(list(states))
            df = pd.concat([old[~same], df])        # a rerun on the same day replaces that day
        df.to_csv(path, index=False)
    except Exception as e:
        print("audit log (positions) failed:", e)
