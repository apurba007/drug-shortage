"""Week 5 chart: shortages a 50-drug list would have covered (back-test, 2022-2026).
    python -m src.chart_wk5     (run src.recommend first)
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .chart import BLUE, GREY, INK, INK2, SURFACE, style
from .config import OUT


def main():
    r = pd.read_csv(OUT / "wk5_top50_hits.csv").set_index("approach")
    rows = [("Fewest manufacturers first\n(the usual sole-source rule)", "Fewest manufacturers first (today)", GREY),
            ("50 drugs picked\nat random", "Random 50 drugs", GREY),
            ("Injectables first,\ncontrolled substances on top", "Injectables first, then controlled", BLUE)]
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
    fig.patch.set_facecolor(SURFACE)
    style(ax)
    for i, (lab, key, col) in enumerate(rows):
        h, lo, hi = r.loc[key, ["hits", "lo", "hi"]]
        ax.bar(i, h, width=0.5, color=col, zorder=3)
        ax.errorbar(i, h, yerr=[[max(h - lo, 0)], [max(hi - h, 0)]], color=INK2, capsize=6, lw=1.2, zorder=4)
        ax.text(i + 0.29, max(h, 0.35), f"{h:.1f}" if h % 1 else f"{h:.0f}", va="center", ha="left",
                fontsize=14, fontweight="bold", color=INK)
    ax.set_xticks(range(3))
    ax.set_xticklabels([x[0] for x in rows], fontsize=10, color=INK)
    ax.set_ylim(0, 10)
    ax.set_ylabel("New shortages covered (out of 22)", fontsize=10, color=INK2)
    fig.suptitle("A 50-drug safety-stock list built from injectables would have covered 4 to 5\n"
                 "of the 22 new shortages in 2022-2026. The usual fewest-makers rule covered none.",
                 x=0.06, ha="left", fontsize=12, fontweight="bold", color=INK, y=0.97)
    fig.text(0.06, 0.015, "Back-test on 1,348 generic drugs on the market 12/31/2021, using only what was known then. "
             "Bars: 95% range (Wilson). Source: openFDA, FDA NDC Directory.", fontsize=7, color=INK2)
    fig.subplots_adjust(top=0.82, bottom=0.17, left=0.1, right=0.97)
    fig.savefig(OUT / "wk5_chart_top50.png", facecolor=SURFACE)
    print("saved", OUT / "wk5_chart_top50.png")


if __name__ == "__main__":
    main()
