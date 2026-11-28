"""Monthly-rebalanced backtest of the factor strategy.
Compares it with three benchmarks:
  nifty50_price   = Nifty 50 index (^NSEI), price only, no dividends
  nifty50_etf_tr  = Nifty 50 ETF (NIFTYBEES.NS) adjusted close, includes dividends
  equal_weight_40 = equal-weight portfolio of every eligible stock in the universe,
                    rebalanced monthly (shows what the stock list alone gives you)
Run:  python backtest.py
"""
import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import TOP_N, COST, BACKTEST_YEARS, RESULTS_DIR, DATA_DIR, DATA_START
from data import load_prices
from factors import compute_factors, score_stocks

BENCHMARK_TR = "NIFTYBEES.NS"   # Nifty 50 ETF: total-return proxy


def load_nifty_tr():
    """Adjusted close of the Nifty 50 ETF (includes dividends). Cached in data/."""
    cache = DATA_DIR / "nifty_etf.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    b = yf.download(BENCHMARK_TR, start=DATA_START, auto_adjust=False,
                    progress=False, threads=False)
    s = b["Adj Close"]
    s = (s.iloc[:, 0] if isinstance(s, pd.DataFrame) else s).dropna()
    if not s.empty:
        pd.to_pickle(s, cache)
    return s


def period_return(series, d, nxt):
    """Return of a price series between two dates."""
    return series.loc[:nxt].iloc[-1] / series.loc[:d].iloc[-1] - 1


def metrics(monthly_ret):
    eq = (1 + monthly_ret).cumprod()
    n = len(monthly_ret)
    cagr = eq.iloc[-1] ** (12 / n) - 1
    vol = monthly_ret.std() * np.sqrt(12)
    sharpe = monthly_ret.mean() * 12 / vol if vol else np.nan   # risk-free rate = 0
    mdd = (eq / eq.cummax() - 1).min()
    return {"CAGR": cagr, "Volatility": vol, "Sharpe": sharpe, "Max drawdown": mdd}


def run_backtest(adj, close, divs, bench, bench_tr):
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
        eligible = list(ranked.index)                    # stocks with full 3y history at d

        stock_ret = (adj.loc[nxt, picks] / adj.loc[d, picks] - 1).fillna(0.0)
        turnover = len(set(picks) - prev) / TOP_N        # share of portfolio replaced
        strategy = stock_ret.mean() - turnover * 2 * COST    # sell + buy cost

        all_ret = (adj.loc[nxt, eligible] / adj.loc[d, eligible] - 1).fillna(0.0)
        rows.append({
            "date": nxt,
            "strategy": strategy,
            "equal_weight_40": all_ret.mean(),           # no trading cost applied
            "nifty50_etf_tr": period_return(bench_tr, d, nxt),
            "nifty50_price": period_return(bench, d, nxt),
            "holdings": ",".join(p.replace(".NS", "") for p in picks),
        })
        prev = set(picks)
    return pd.DataFrame(rows).set_index("date")


def main():
    adj, close, divs, bench = load_prices()
    bench_tr = load_nifty_tr()
    if bench_tr.empty:
        print("WARNING: could not download NIFTYBEES.NS; using the price index instead.")
        bench_tr = bench

    res = run_backtest(adj, close, divs, bench, bench_tr)
    cols = ["strategy", "equal_weight_40", "nifty50_etf_tr", "nifty50_price"]
    eq = (1 + res[cols]).cumprod()
    eq.to_csv(RESULTS_DIR / "backtest_equity.csv")
    res.to_csv(RESULTS_DIR / "backtest_monthly.csv")

    table = pd.DataFrame({c: metrics(res[c]) for c in cols})
    table.to_csv(RESULTS_DIR / "backtest_metrics.csv")
    print(table.round(3))

    edge = table.loc["CAGR", "strategy"] - table.loc["CAGR", "equal_weight_40"]
    print(f"\nCAGR gap, strategy minus equal-weight list: {edge:.3f}")
    print("This gap is what the ranking adds. The rest comes from the stock list.")

    ax = eq.plot(figsize=(10, 5), title="Growth of 1 rupee: strategy vs benchmarks")
    ax.set_ylabel("Portfolio value (start = 1)")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "backtest_chart.png", dpi=150)
    print("Saved results to", RESULTS_DIR)


if __name__ == "__main__":
    main()
