"""Backtest EVERY strategy in strategies.py with identical rules and costs, then report:
full metrics vs the Nifty ETF (with dividends), rolling 3-year win rate, first vs second
half consistency, and sensitivity to transaction costs.
Run:  python backtest_variants.py
"""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import COST, BACKTEST_YEARS, RESULTS_DIR
from data import load_prices
from backtest import period_return, load_nifty_tr
from strategies import STRATEGIES
from analytics import full_metrics, rolling_win_rate, half_cagrs, RISK_FREE

COST_LEVELS = [0.001, 0.0025, 0.005]


def month_pairs(adj):
    start = adj.index[-1] - pd.DateOffset(years=BACKTEST_YEARS)
    ends = pd.Series(adj.index, index=adj.index).groupby(adj.index.to_period("M")).last()
    ends = [d for d in ends if d >= start]
    return list(zip(ends[:-1], ends[1:]))


def compute_picks(adj, close, divs):
    """Decisions depend on data only, not on cost, so compute them once."""
    return [(d, nxt, {name: fn(adj, close, divs, d) for name, fn in STRATEGIES.items()})
            for d, nxt in month_pairs(adj)]


def returns_from_picks(adj, picks_list, benches, cost):
    prev = {name: set() for name in STRATEGIES}
    rows = []
    for d, nxt, decisions in picks_list:
        row = {"date": nxt}
        for name, (picks, n) in decisions.items():
            gross = 0.0
            if picks:
                gross = (adj.loc[nxt, picks] / adj.loc[d, picks] - 1).fillna(0.0).sum() / n
            turnover = len(set(picks) - prev[name]) / n
            row[name] = gross - turnover * 2 * cost
            prev[name] = set(picks)
        for bname, series in benches.items():
            row[bname] = period_return(series, d, nxt)
        rows.append(row)
    return pd.DataFrame(rows).set_index("date")


def main():
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 220)
    adj, close, divs, bench = load_prices()
    bench_tr = load_nifty_tr()
    if bench_tr.empty:
        print("WARNING: NIFTYBEES.NS unavailable; using the price index as the benchmark.")
        bench_tr = bench
    benches = {"nifty50_etf_tr": bench_tr, "nifty50_price": bench}
    names = list(STRATEGIES)

    picks_list = compute_picks(adj, close, divs)
    res = returns_from_picks(adj, picks_list, benches, COST)
    ref = res["nifty50_etf_tr"]

    metrics = pd.DataFrame({c: full_metrics(res[c], ref) for c in res.columns}).T
    win = pd.Series({n: rolling_win_rate(res[n], ref) for n in names},
                    name="3y rolling win rate vs Nifty ETF")
    halves = pd.DataFrame({n: half_cagrs(res[n]) for n in names},
                          index=["CAGR first half", "CAGR second half"]).T
    sens = pd.DataFrame({
        f"cost {c:.2%}": (1 + returns_from_picks(adj, picks_list, benches, c)[names]).prod()
                         ** (12 / len(res)) - 1
        for c in COST_LEVELS})

    metrics.to_csv(RESULTS_DIR / "variants_metrics.csv")
    (1 + res).cumprod().to_csv(RESULTS_DIR / "variants_equity.csv")
    sens.to_csv(RESULTS_DIR / "variants_cost_sensitivity.csv")

    text = (f"Backtest of all strategies. Cost per trade {COST:.2%}, risk-free rate {RISK_FREE:.1%}, "
            f"benchmark for alpha/beta/capture: Nifty 50 ETF (NIFTYBEES.NS, includes dividends).\n\n"
            f"FULL METRICS\n{metrics.round(3).to_string()}\n\n"
            f"ROLLING 3-YEAR WIN RATE (overlapping windows)\n{win.round(2).to_string()}\n\n"
            f"CONSISTENCY: FIRST VS SECOND HALF\n{halves.round(3).to_string()}\n\n"
            f"COST SENSITIVITY (CAGR)\n{sens.round(3).to_string()}\n")
    (RESULTS_DIR / "variants_report.txt").write_text(text, encoding="utf-8")
    print(text)

    (1 + res).cumprod().plot(figsize=(11, 5), title="All strategies: growth of 1 rupee")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "variants_chart.png", dpi=150)
    print("Saved to", RESULTS_DIR)


if __name__ == "__main__":
    main()
