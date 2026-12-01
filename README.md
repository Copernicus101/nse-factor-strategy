# NSE Stock Strategy Project

Built by Affaan, first-year B.Tech CSE (AI) student, as a learning project in Python and finance.

**Live paper test: 2 Dec to 31 Dec 2026. Rules frozen on 2 Dec 2026.**

## What this project is
A program that tests six simple stock-picking strategies on 40 Indian (NSE) stocks.
First it replays each strategy on the past 10 years of prices (a "backtest"). Then it runs
all of them on virtual money for one month in real market conditions ("paper trading").
No real money is used, and this is not investment advice.

## The question
Can simple rules, using only past prices, beat the market? And does the result still hold
on new data the rules were not built on?

## How it works
1. Download daily prices for 40 stocks from Yahoo Finance.
2. Each strategy picks up to 10 stocks, once a month, using the closing prices.
3. Backtest: replay this every month for 10 years and compare with the Nifty 50 index.
4. Paper trading: from 2 Dec, each strategy "buys" with the same virtual Rs 10 lakh.
   A daily update records the portfolio values, and a report compares the strategies.

The program never uses future data. A test in `tests.py` checks this by scrambling future
prices and confirming the picks do not change.

## The six strategies
| Strategy | What it does |
|---|---|
| `factor_rank` | Scores each stock on six things (growth, return for the risk taken, recent momentum, how bumpy the price is, biggest past fall, dividends) and buys the top 10 |
| `rank_trend` | Same top 10, but skips any stock priced below its 200-day average (a sign of a downtrend) and keeps that money in cash |
| `momentum_only` | Buys the 10 stocks that rose the most over the past year (ignoring the last month) |
| `low_vol` | Buys the 10 stocks whose prices move around the least |
| `reversal` | Buys the 10 stocks that fell the most last month, betting some will bounce back |
| `equal_weight` | Buys all 40 stocks equally. This is the baseline: a strategy that cannot beat it adds nothing |

## What I expect (written 2 Dec 2026, before the live test)
This is a beginner's interest project in coding and finance. These are starting guesses
based on what each idea is designed to do, not predictions I am confident about.
One month is too short to prove any of them.

**The six things `factor_rank` looks at, and what each should reward**
- Growth (3-year CAGR): fast-growing stocks may keep doing well.
- Return for the risk taken (Sharpe ratio): favours steady gainers over lucky spikes.
- Momentum: recent winners may keep rising for a while.
- Price bumpiness (volatility): calmer stocks should have smaller swings.
- Biggest past fall (max drawdown): stocks that fell less before may hold up better in a drop.
- Dividends: dividend-paying companies may be steadier.

**The strategies**
- factor_rank: about as good as `equal_weight`, maybe slightly better, because it mixes
  several signals. Its ups and downs should be similar to the whole list.
- rank_trend: smaller falls than `factor_rank` in a down month, but it may earn less in a
  rising month because some money sits in cash.
- momentum_only: does well if the market keeps trending, and falls harder if it suddenly turns.
- low_vol: smaller ups and downs than the others, and it may lag if the market rises quickly.
- reversal: the one I am least sure about. It gains if last month's losers bounce back and
  loses if they keep falling. I included it to see what happens.
- equal_weight: the baseline. A strategy that cannot beat it is not adding value.

**Overall:** the main goal is to learn how to test an idea properly: compare against a
baseline, avoid using future data, and write down the limitations.

## Words used
| Word | Meaning |
|---|---|
| Backtest | Testing a strategy on past data |
| Paper trading | Trading with pretend money in real time |
| CAGR | Average yearly growth rate |
| Sharpe ratio | Return earned for each unit of risk. Higher is better |
| Max drawdown | The biggest fall from a peak. Smaller is better |
| Benchmark | An index to compare against (here the Nifty 50) |
| Survivorship bias | Testing only companies that still exist, which makes past results look better than they were |

## How to run
Install the libraries once: `pip install -r requirements.txt`

| Command | What it does |
|---|---|
| `python tests.py` | Runs the checks |
| `python backtest_variants.py` | Backtests all six strategies |
| `python paper_trade.py init` and `python strategy_race.py init` | Starts paper trading (once) |
| `python paper_trade.py update` and `python strategy_race.py update` | Daily update after 4 pm IST |
| `python -m streamlit run dashboard.py` | Opens the dashboard |

Results are saved in the `results` folder, with daily reports in `results/reports`
and logs of every decision in `results/logs`.

## Results
To be added after the live test ends on 31 Dec 2026.

## Limitations
- **The stock list was picked in 2026.** It leaves out companies that failed or were removed
  along the way, so the 10-year results look better than they really would have been.
- **One month is too short to prove anything.** The live test only shows that the process works.
- **Trading is simplified.** It assumes buying at the closing price with a flat 0.25% cost per trade,
  and ignores taxes and how easily a stock can be bought or sold.
- **Yahoo Finance data can have errors and delays.**
- **Six strategies were tested on the same 10 years,** so the best past result may be partly luck.
  The six-factor weights were chosen by hand and were not tuned.
- **Daily data only.** Nothing here trades during the day or at high speed.

## Next steps
From January: a dashboard page showing how each strategy does in different market conditions,
such as calm or volatile periods.

## Disclaimer
For learning only. Nothing here is investment advice.
