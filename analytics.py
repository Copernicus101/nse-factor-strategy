"""Performance analytics on monthly return series."""
import numpy as np
import pandas as pd

RISK_FREE = 0.065   # annual rate, roughly the 10-year Indian government bond yield. Edit if needed.


def _safe(a, b):
    return np.nan if pd.isna(b) or b == 0 else a / b


def full_metrics(r, bench, rf=RISK_FREE):
    """r, bench: monthly return Series. Sharpe, Sortino, alpha and beta use the risk-free rate."""
    rf_m = (1 + rf) ** (1 / 12) - 1
    b = bench.loc[r.index]
    n = len(r)
    eq = (1 + r).cumprod()
    cagr = eq.iloc[-1] ** (12 / n) - 1
    vol = r.std() * np.sqrt(12)
    ex, bx = r - rf_m, b - rf_m
    downside = np.sqrt((np.minimum(ex, 0) ** 2).mean()) * np.sqrt(12)
    mdd = (eq / eq.cummax() - 1).min()
    beta = _safe(np.cov(ex, bx)[0, 1], bx.var())
    alpha = (ex.mean() - beta * bx.mean()) * 12
    up, down = b > 0, b < 0
    return {
        "CAGR": cagr,
        "Volatility": vol,
        "Sharpe (rf-adj)": _safe(ex.mean() * 12, vol),
        "Sortino": _safe(ex.mean() * 12, downside),
        "Max drawdown": mdd,
        "Calmar": _safe(cagr, abs(mdd)),
        "Alpha (ann.)": alpha,
        "Beta": beta,
        "Up capture": _safe(r[up].mean(), b[up].mean()),
        "Down capture": _safe(r[down].mean(), b[down].mean()),
    }


def rolling_win_rate(r, bench, months=36):
    """Share of rolling 3-year windows in which r beat the benchmark.
    Windows overlap heavily, so they are not independent observations."""
    roll = lambda s: (1 + s).rolling(months).apply(np.prod, raw=True) - 1
    a, b = roll(r), roll(bench.loc[r.index])
    ok = a.notna() & b.notna()
    return float((a[ok] > b[ok]).mean()) if ok.any() else np.nan


def half_cagrs(r):
    """CAGR of the first and second half of the sample, to check consistency over time."""
    h = len(r) // 2
    f = lambda s: (1 + s).prod() ** (12 / len(s)) - 1
    return f(r.iloc[:h]), f(r.iloc[h:])
