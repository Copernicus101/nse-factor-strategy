"""All settings live here. Change numbers here, not inside other files."""
from pathlib import Path

BASE = Path(__file__).parent
DATA_DIR = BASE / "data"
RESULTS_DIR = BASE / "results"
DATA_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

# Universe: large/mid-cap NSE names. Verify tickers on finance.yahoo.com;
# any ticker that fails to download is skipped automatically.
# NOTE: this list is chosen today, so it has survivorship bias (see README).
UNIVERSE = [
    "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK", "BAJFINANCE", "TITAN",
    "ASIANPAINT", "EICHERMOT", "HINDUNILVR", "ITC", "LT", "MARUTI", "SUNPHARMA",
    "ADANIENT", "DIVISLAB", "PIDILITIND", "DMART", "TRENT", "BAJAJ-AUTO", "HAL",
    "POLYCAB", "DIXON", "SBIN", "AXISBANK", "KOTAKBANK", "NESTLEIND", "BRITANNIA",
    "COALINDIA", "NTPC", "POWERGRID", "ONGC", "TATASTEEL", "HINDALCO", "M&M",
    "ULTRACEMCO", "WIPRO", "HCLTECH", "BAJAJFINSV", "CIPLA",
]
TICKERS = [t + ".NS" for t in UNIVERSE]
BENCHMARK = "^NSEI"  # Nifty 50

DATA_START = "2012-01-01"   # extra years so the first backtest date has 3y history
BACKTEST_YEARS = 10
TOP_N = 10                  # stocks held at once
COST = 0.0025                # 0.25% cost per buy or sell
START_CAPITAL = 1_000_000   # virtual rupees for paper trading

# Factor weights (must add up to 1). Higher score = better stock.
WEIGHTS = {
    "cagr_3y": 0.25,         # 3-year annual growth rate
    "sharpe_3y": 0.20,       # return per unit of risk
    "momentum_12_1": 0.20,   # 12-month return, skipping the latest month
    "volatility": 0.15,      # lower is better
    "max_drawdown": 0.10,    # smaller fall is better
    "dividend_yield": 0.10,  # trailing 12-month dividend / price
}
