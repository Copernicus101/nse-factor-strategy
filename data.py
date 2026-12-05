"""Downloads and caches price data from Yahoo Finance."""
import pandas as pd
import yfinance as yf
from config import TICKERS, BENCHMARK, DATA_START, DATA_DIR


def _single(df_field):
    return df_field.iloc[:, 0] if isinstance(df_field, pd.DataFrame) else df_field


def load_prices(use_cache=True, start=DATA_START):
    """Returns (adj, close, divs, bench).
    adj   = adjusted close (includes dividends/splits) -> used for returns
    close = raw close -> used for dividend yield and paper-trade prices
    divs  = dividends paid per share per day
    bench = Nifty 50 index level
    """
    cache = DATA_DIR / "prices.pkl"
    if use_cache and cache.exists():
        return pd.read_pickle(cache)

    raw = yf.download(TICKERS, start=start, auto_adjust=False, actions=True,
                      progress=False, group_by="column", threads=False)
    adj = raw["Adj Close"].dropna(axis=1, how="all")
    close = raw["Close"][adj.columns]
    divs = raw["Dividends"][adj.columns].fillna(0.0)

    # Yahoo can return a newest row with few or no prices (new calendar day, market not
    # yet traded). Drop trailing rows where fewer than 90% of tickers have a price.
    coverage = adj.notna().sum(axis=1) >= 0.9 * adj.shape[1]
    last_ok = coverage[coverage].index[-1]
    adj, close, divs = adj.loc[:last_ok], close.loc[:last_ok], divs.loc[:last_ok]

    b = yf.download(BENCHMARK, start=start, auto_adjust=False, progress=False)
    bench = _single(b["Close"]).dropna().loc[:last_ok]

    out = (adj, close, divs, bench)
    pd.to_pickle(out, cache)
    return out
