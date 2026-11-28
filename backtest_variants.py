"""Backtest EVERY strategy in strategies.py with the same rules and costs.
Run:  python backtest_variants.py
"""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import COST, BACKTEST_YEARS, RESULTS_DIR
from data import load_prices
from backtest import metrics, period_return
from strategies import STRATEGIES


def run_variants(adj, close, divs, bench):
    start = adj.index[-1] - pd.DateOffset(years=BACKTEST_YEARS)
    month_ends = pd.Series(adj.index, index=adj.index).groupby(adj.index.to_period("M")).last()
    month_ends = [d for d in month_ends if d >= start]

    prev = {name: set() for name in STRATEGIES}
    rows = []
    for d, nxt in zip(month_ends[:-1], month_ends[1:]):
        row = {"date": nxt}
        for name, fn in STRATEGIES.items():
            picks, n = fn(adj, close, divs, d)
            gross = 0.0
            if picks:
                gross = (adj.loc[nxt, picks] / adj.loc[d, picks] - 1).fillna(0.0).sum() / n
            turnover = len(set(picks) - prev[name]) / n
            row[name] = gross - turnover * 2 * COST
            prev[name] = set(picks)
        row["nifty50_price"] = period_return(bench, d, nxt)
        rows.append(row)
    return pd.DataFrame(rows).set_index("date")


def main():
    adj, close, divs, bench = load_prices()
    res = run_variants(adj, close, divs, bench)
    eq = (1 + res).cumprod()
    eq.to_csv(RESULTS_DIR / "variants_equity.csv")
    table = pd.DataFrame({c: metrics(res[c]) for c in res.columns})
    table.to_csv(RESULTS_DIR / "variants_metrics.csv")
    print(table.T.round(3))

    ax = eq.plot(figsize=(11, 5), title="All strategies: growth of 1 rupee")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "variants_chart.png", dpi=150)
    print("Saved to", RESULTS_DIR)


if __name__ == "__main__":
    main()
