"""Sanity tests. Run:  python tests.py
The most important one proves the strategies never use future data (no look-ahead bias)."""
import numpy as np
import pandas as pd
from config import WEIGHTS
from strategies import STRATEGIES
from analytics import full_metrics
from backtest_variants import returns_from_picks


def make_data(seed=0, n_days=1400, n_stocks=15):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n_days)
    cols = [f"S{i}.NS" for i in range(n_stocks)]
    adj = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.015, (n_days, n_stocks)), 0)),
                       index=idx, columns=cols)
    divs = pd.DataFrame(0.0, index=idx, columns=cols)
    divs.iloc[::250] = 1.0
    return adj, adj * 0.98, divs


def test_no_lookahead():
    adj, close, divs = make_data()
    d = adj.index[1100]
    rng = np.random.default_rng(1)
    adj2, close2, divs2 = adj.copy(), close.copy(), divs.copy()
    future = adj.index > d
    adj2[future] = rng.uniform(1, 1000, (future.sum(), adj.shape[1]))   # scramble the future
    close2[future] = adj2[future] * 0.98
    divs2[future] = 99.0
    for name, fn in STRATEGIES.items():
        assert fn(adj, close, divs, d) == fn(adj2, close2, divs2, d), f"{name} uses future data"


def test_weights_sum_to_one():
    assert abs(sum(WEIGHTS.values()) - 1) < 1e-9


def test_metrics_constant_return():
    r = pd.Series(0.01, index=pd.date_range("2020-01-31", periods=24, freq="ME"))
    m = full_metrics(r, r)
    assert abs(m["CAGR"] - (1.01 ** 12 - 1)) < 1e-9
    assert m["Max drawdown"] == 0
    assert abs(m["Beta"] - 1) < 1e-9 or np.isnan(m["Beta"])


def test_no_cost_without_turnover():
    adj, close, divs = make_data()
    d1, d2, d3 = adj.index[1000], adj.index[1050], adj.index[1100]
    picks = (["S0.NS", "S1.NS"], 2)
    decisions = {name: picks for name in STRATEGIES}
    bench = adj["S0.NS"]
    res = returns_from_picks(adj, [(d1, d2, decisions), (d2, d3, decisions)],
                             {"b": bench}, cost=0.01)
    gross2 = (adj.loc[d3, picks[0]] / adj.loc[d2, picks[0]] - 1).sum() / 2
    first_gross = (adj.loc[d2, picks[0]] / adj.loc[d1, picks[0]] - 1).sum() / 2
    assert abs(res["factor_rank"].iloc[1] - gross2) < 1e-12          # no cost: same holdings
    assert abs(res["factor_rank"].iloc[0] - (first_gross - 2 * 0.01)) < 1e-12   # entry costs


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("passed:", name)
    print("all tests passed")
