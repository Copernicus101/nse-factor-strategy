"""Computes factor scores. Uses ONLY data up to `asof`, so there is no look-ahead."""
import numpy as np
import pandas as pd
from config import WEIGHTS

YEAR = 252  # trading days per year


def compute_factors(adj, close, divs, asof):
    adj = adj.loc[:asof]
    close = close.loc[:asof]
    divs = divs.loc[:asof]
    if len(adj) < 3 * YEAR + 1:
        return pd.DataFrame()

    w3 = adj.iloc[-3 * YEAR:]
    ok = w3.columns[w3.notna().all()]          # need full 3y history
    w3 = w3[ok]
    rets = w3.pct_change().dropna()

    f = pd.DataFrame(index=ok)
    f["cagr_3y"] = (w3.iloc[-1] / w3.iloc[0]) ** (1 / 3) - 1
    f["volatility"] = rets.iloc[-YEAR:].std() * np.sqrt(YEAR)
    f["sharpe_3y"] = rets.mean() * YEAR / (rets.std() * np.sqrt(YEAR))
    f["max_drawdown"] = (w3 / w3.cummax() - 1).min()          # negative number
    f["momentum_12_1"] = adj[ok].iloc[-22] / adj[ok].iloc[-YEAR - 1] - 1
    f["dividend_yield"] = divs[ok].iloc[-YEAR:].sum() / close[ok].iloc[-1]
    return f.dropna()


def score_stocks(f):
    """Rank each factor 0-1, flip 'lower is better' ones, weighted sum."""
    if f.empty:
        return f
    r = f.rank(pct=True)
    r["volatility"] = 1 - r["volatility"]
    # max_drawdown is negative, so a higher value (closer to 0) is already better
    f = f.copy()
    f["score"] = sum(r[k] * w for k, w in WEIGHTS.items())
    return f.sort_values("score", ascending=False)
