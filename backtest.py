"""Monthly-rebalanced backtest of the factor strategy vs Nifty 50.
Run:  python backtest.py
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import TOP_N, COST, BACKTEST_YEARS, RESULTS_DIR
from data import load_prices
from factors import compute_factors, score_stocks


def metrics(monthly_ret):
    eq = (1 + monthly_ret).cumprod()
    n = len(monthly_ret)
    cagr = eq.iloc[-1] ** (12 / n) - 1
    vol = monthly_ret.std() * np.sqrt(12)
    sharpe = monthly_ret.mean() * 12 / vol if vol else np.nan   # risk-free rate = 0
    mdd = (eq / eq.cummax() - 1).min()
    return {"CAGR": cagr, "Volatility": vol, "Sharpe": sharpe, "Max drawdown": mdd}


def run_backtest(adj, close, divs, bench):
    last = adj.index[-1]
    start = last - pd.DateOffset(years=BACKTEST_YEARS)
    month_ends = pd.Series(adj.index, index=adj.index).groupby(adj.index.to_period("M")).last()
    month_ends = [d for d in month_ends if d >= start]

    rows, prev = [], set()
    for d, nxt in zip(month_ends[:-1], month_ends[1:]):
        ranked = score_stocks(compute_factors(adj, close, divs, d))
        if ranked.empty:
            continue
        picks = list(ranked.head(TOP_N).index)
        stock_ret = (adj.loc[nxt, picks] / adj.loc[d, picks] - 1).fillna(0.0)
        turnover = len(set(picks) - prev) / TOP_N        # share of portfolio replaced
        port = stock_ret.mean() - turnover * 2 * COST    # sell + buy cost
        b = bench.loc[:nxt].iloc[-1] / bench.loc[:d].iloc[-1] - 1
        rows.append({"date": nxt, "strategy": port, "nifty50": b,
                     "holdings": ",".join(p.replace(".NS", "") for p in picks)})
        prev = set(picks)
    return pd.DataFrame(rows).set_index("date")


def main():
    adj, close, divs, bench = load_prices()
    res = run_backtest(adj, close, divs, bench)
    eq = (1 + res[["strategy", "nifty50"]]).cumprod()
    eq.to_csv(RESULTS_DIR / "backtest_equity.csv")
    res.to_csv(RESULTS_DIR / "backtest_monthly.csv")

    table = pd.DataFrame({"Strategy": metrics(res["strategy"]),
                          "Nifty 50": metrics(res["nifty50"])})
    table.to_csv(RESULTS_DIR / "backtest_metrics.csv")
    print(table.round(3))

    ax = eq.plot(figsize=(10, 5), title="Factor strategy vs Nifty 50 (growth of 1 rupee)")
    ax.set_ylabel("Portfolio value (start = 1)")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "backtest_chart.png", dpi=150)
    print("Saved results to", RESULTS_DIR)


if __name__ == "__main__":
    main()
