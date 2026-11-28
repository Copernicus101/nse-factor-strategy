"""Leave this running on trading days (start it around 9:10 am IST).
  - 9:15 to 3:30 pm IST: intraday snapshot every 15 minutes
  - 3:45 pm IST: official daily update + report, then it exits
Run:  python run_live.py
Needs the laptop awake and online. On NSE holidays it just repeats the last close.
"""
import time
from datetime import datetime, timezone, timedelta
import strategy_race as race

IST = timezone(timedelta(hours=5, minutes=30))
OPEN, CLOSE, REPORT_AT = 9 * 60 + 15, 15 * 60 + 30, 15 * 60 + 45
POLL_SECONDS = 15 * 60


def main():
    while True:
        t = datetime.now(IST)
        if t.weekday() >= 5:
            print("Weekend: markets are closed.")
            return
        minute = t.hour * 60 + t.minute
        if minute < OPEN:
            time.sleep(30)
        elif minute <= CLOSE:
            try:
                race.snapshot()
            except Exception as e:                      # keep the loop alive
                print("Snapshot failed:", e)
            time.sleep(POLL_SECONDS)
        elif minute < REPORT_AT:
            time.sleep(30)
        else:
            race.update()
            return


if __name__ == "__main__":
    main()
