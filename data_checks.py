"""Data quality checks. Run before starting the live test:
    python data_checks.py          # checks the cached backtest data
    python data_checks.py fresh    # downloads fresh data first
"""
import sys
import pandas as pd
from config import TICKERS, RESULTS_DIR
from data import load_prices


def check_universe(adj):
    """Tickers that were requested but did not download."""
    return sorted(set(TICKERS) - set(adj.columns))


def check_latest_row(adj):
    """Tickers with no price on the latest date."""
    return [t for t in adj.columns if pd.isna(adj[t].iloc[-1])]


def build_report(adj):
    last = adj.index[-1]
    missing = check_universe(adj)
    stale = [t for t in adj.columns if adj[t].last_valid_index() < last - pd.Timedelta(days=5)]
    first = adj.apply(lambda c: c.first_valid_index())
    late = [t for t in adj.columns if first[t] > adj.index[0] + pd.DateOffset(years=2)]
    rets = adj.pct_change(fill_method=None).stack()
    big = rets[rets.abs() > 0.4]
    lines = [
        f"Universe: {len(TICKERS)} requested, {adj.shape[1]} downloaded.",
        "Missing tickers: " + (", ".join(missing) if missing else "none"),
        f"Latest price date: {last.date()} ({adj.shape[1] - len(check_latest_row(adj))} of "
        f"{adj.shape[1]} tickers have a price that day)",
        "Stale tickers (no price in the last 5 days): " + (", ".join(stale) if stale else "none"),
        "Late-start tickers (limited early history): " + (", ".join(late) if late else "none"),
        f"Daily moves above 40% (real events or data errors, check them): {len(big)}",
    ]
    for (d, t), v in big.head(15).items():
        lines.append(f"  {t} {d.date()} {v * 100:+.0f}%")
    return "\n".join(lines)


if __name__ == "__main__":
    adj = load_prices(use_cache="fresh" not in sys.argv)[0]
    text = build_report(adj)
    (RESULTS_DIR / "data_quality.txt").write_text(text, encoding="utf-8")
    print(text)
