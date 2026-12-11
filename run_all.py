"""Run the whole project in order, Week 2 to Week 8, and save every output.

    python run_all.py                              # everything (about a minute on an M-series Mac)
    python run_all.py --skip-check --skip-build    # reuse the drug tables already in data/processed

Everything printed is also saved to output/run_log.txt. The final numbers end up in
output/FINAL_SUMMARY.md and output/final_numbers.csv.
"""
import argparse
import sys
import time
from datetime import datetime

from src import (appendix, build_table, chart, chart_wk5, check_data, final, findings, method, network_wk7,
                 recommend)
from src.config import OUT


class Tee:
    """Send print() to the screen and to the log file."""
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s)

    def flush(self):
        for st in self.streams:
            st.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-check", action="store_true", help="skip the Week 2 data check")
    ap.add_argument("--skip-build", action="store_true", help="reuse data/processed/drugs_*.csv")
    args = ap.parse_args()

    steps = []
    if not args.skip_check:
        steps.append(("Week 2 - check the raw data", check_data.main))
    if not args.skip_build:
        steps.append(("Week 3 - build the 2019 and 2021 drug tables", lambda: build_table.main([2019, 2021])))
    steps += [
        ("Week 3 - findings (Three Things Card)", findings.main),
        ("Week 3 - chart for the biggest finding", chart.main),
        ("Week 4 - method vs alternative vs baselines", lambda: method.main(False)),
        ("Week 5 - method again with the leak fixed (later shortages kept as negatives)", lambda: method.main(True)),
        ("Week 5 - the one number and today's watchlist", recommend.main),
        ("Week 5 - chart for the recommendation", chart_wk5.main),
        ("Week 7 - supplier network with FDA's application holders (Drugs@FDA)", network_wk7.main),
        ("Week 7-8 - appendix slides A1 and A2", appendix.main),
        ("Week 8 - final summary", final.main),
    ]

    log = open(OUT / "run_log.txt", "w")
    out = sys.stdout
    sys.stdout = Tee(out, log)
    start = time.time()
    try:
        print(f"run started {datetime.now():%Y-%m-%d %H:%M}  |  python {sys.version.split()[0]}")
        for title, fn in steps:
            t = time.time()
            print("\n" + "=" * 90 + f"\n{title}\n" + "=" * 90)
            fn()
            print(f"[{time.time() - t:.0f}s]")
        print(f"\nall done in {(time.time() - start) / 60:.1f} min. Outputs are in {OUT}")
    finally:
        sys.stdout = out
        log.close()


if __name__ == "__main__":
    main()
