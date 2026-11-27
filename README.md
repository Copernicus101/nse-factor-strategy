# NSE Factor Strategy: Backtest + Paper Trading

A rule-based stock-selection bot for NSE stocks. It ranks stocks on six factors, backtests
the ranking over 10 years against the Nifty 50, then forward-tests it with virtual money.

## Setup (once)
1. Install Python 3.10+ from python.org
2. In this folder: `pip install -r requirements.txt`

## Run
| Step | Command | What it does |
|---|---|---|
| 1 | `python backtest.py` | 10-year monthly-rebalanced backtest vs Nifty 50. Saves a chart and metrics in `results/` |
| 2 | `python paper_trade.py init` | Buys the top 10 ranked stocks with virtual Rs 10 lakh at the latest close |
| 3 | `python paper_trade.py update` | Run once daily after 3:30 pm IST. Logs portfolio value vs Nifty |
| 4 | `streamlit run dashboard.py` | Dashboard: equity curve, positions, trade log, TradingView chart |

Run step 2 on your December start date. Optional: `python paper_trade.py rebalance` to re-pick stocks.
If you change `UNIVERSE` or the date range in `config.py`, delete `data/prices.pkl` so data is re-downloaded.

## How the ranking works
Each factor is ranked 0-1 across the universe, "lower is better" factors are flipped,
and the weighted sum (weights in `config.py`) is the score:
3y CAGR, 3y Sharpe, 12-1 month momentum, volatility, max drawdown, dividend yield.
At every rebalance date only data available up to that date is used (no look-ahead).

## Limitations (put these in your write-up)
- **Survivorship bias:** the stock list is chosen today, so past losers are missing. Backtest results are overstated.
- One month of paper trading is too short to prove skill. It demonstrates process.
- No taxes, slippage, or liquidity limits. Flat 0.1% cost assumed.
- Yahoo Finance data can have errors or missing tickers.
- Weights are hand-chosen, not optimised. Do not tune them on the backtest and then call it a result.

## Next step: the ML layer
Once this works, add a scikit-learn RandomForest that predicts next-month returns from the
same factors, and compare its backtest against the plain ranking.
