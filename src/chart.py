"""Week 3 chart for the biggest finding (also slide 1 of the Week 8 deck).
    python -m src.chart

Also holds the colours and axis style shared by every chart (chart_wk5.py, appendix.py).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from .config import OUT, TEST_YEAR
from .findings import load_table

SURFACE, INK, INK2, GRID, GREY, BLUE, ORANGE = ("#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df",
                                                 "#a8a7a1", "#2a78d6", "#d9822b")


def style(ax):
    """Bar-chart axes: light background, horizontal grid, only the bottom spine."""
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c3c2b7")
    ax.tick_params(axis="y", colors=INK2, labelsize=9, length=0)
    ax.tick_params(axis="x", length=0)


def main():
    d = load_table()
    g = d.groupby("injectable").shortage.agg(["sum", "count"])
    vals = [g.loc[True], g.loc[False]]
    rates = [v["sum"] / v["count"] * 100 for v in vals]

    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=200)
    fig.patch.set_facecolor(SURFACE)
    style(ax)
    ax.tick_params(axis="x", colors=INK, labelsize=11)
    bars = ax.bar(["Injectables", "All other generics"], rates, width=0.45, color=[BLUE, GREY], zorder=3)
    for b, r, v in zip(bars, rates, vals):
        x = b.get_x() + b.get_width() / 2
        ax.text(x, r + 0.12, f"{r:.1f}%", ha="center", va="bottom", fontsize=15, fontweight="bold", color=INK)
        ax.text(x, r + 0.62, f"{int(v['sum'])} of {int(v['count']):,} drugs", ha="center", va="bottom",
                fontsize=10, color=INK2)
    ax.set_ylim(0, 6.2)
    ax.set_ylabel("Share in a new FDA shortage, 2022-2026", fontsize=10, color=INK2)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}%"))
    fig.suptitle(f"{rates[0]:.1f}% of generic injectables on the market in {TEST_YEAR} went into a new shortage,\n"
                 f"compared with {rates[1]:.1f}% of all other generics", x=0.06, ha="left", fontsize=12.5,
                 fontweight="bold", color=INK, y=0.97)
    fig.text(0.06, 0.015, "Source: openFDA Drug Shortages (pulled 10/25/2026), FDA NDC Directory. "
             f"Generic drugs on the market 12/31/{TEST_YEAR}, n = {len(d):,}.", fontsize=7.5, color=INK2)
    fig.subplots_adjust(top=0.82, bottom=0.12, left=0.11, right=0.97)
    path = OUT / "wk3_chart_injectables.png"
    fig.savefig(path, facecolor=SURFACE)
    print(f"saved {path}")


if __name__ == "__main__":
    main()
