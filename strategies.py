"""Strategy library. Each strategy is a function:
    f(adj, close, divs, d) -> (picks, n_slots)
It may use ONLY data up to date d. Each pick gets weight 1/n_slots; unused slots stay in cash.
To add a strategy: write a function, add it to STRATEGIES. Backtest and live race pick it up.
Decide which strategies to test BEFORE looking at results, and report all of them.
"""
from config import TOP_N
from factors import compute_factors, score_stocks


def factor_rank(adj, close, divs, d):
    """Baseline: top N by the six-factor score (config.py weights)."""
    ranked = score_stocks(compute_factors(adj, close, divs, d))
    return list(ranked.head(TOP_N).index), TOP_N


def rank_trend(adj, close, divs, d):
    """Baseline picks, but only stocks trading above their 200-day average. Rest in cash."""
    picks, n = factor_rank(adj, close, divs, d)
    a = adj.loc[:d]
    ma200 = a.iloc[-200:].mean()
    last = a.iloc[-1]
    return [p for p in picks if last[p] > ma200[p]], n


def momentum_only(adj, close, divs, d):
    """Top N by 12-1 month momentum alone."""
    f = compute_factors(adj, close, divs, d)
    return (list(f["momentum_12_1"].nlargest(TOP_N).index) if not f.empty else []), TOP_N


def low_vol(adj, close, divs, d):
    """N least volatile stocks (1-year volatility)."""
    f = compute_factors(adj, close, divs, d)
    return (list(f["volatility"].nsmallest(TOP_N).index) if not f.empty else []), TOP_N


def reversal(adj, close, divs, d):
    """Short-term reversal: N worst performers over the last ~month."""
    f = compute_factors(adj, close, divs, d)
    if f.empty:
        return [], TOP_N
    a = adj.loc[:d]
    ret1m = (a.iloc[-1] / a.iloc[-22] - 1)[f.index]
    return list(ret1m.nsmallest(TOP_N).index), TOP_N


def equal_weight(adj, close, divs, d):
    """Benchmark: every eligible stock in the universe, equal weight."""
    f = compute_factors(adj, close, divs, d)
    picks = list(f.index)
    return picks, max(len(picks), 1)


STRATEGIES = {
    "factor_rank": factor_rank,
    "rank_trend": rank_trend,
    "momentum_only": momentum_only,
    "low_vol": low_vol,
    "reversal": reversal,
    "equal_weight": equal_weight,
}
