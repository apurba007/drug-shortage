"""Week 7-8: the two appendix slides from the question bank.

    python -m src.appendix      (needs the drug tables; run src.build_table first)

A1  "Same test, two periods": top-50 hits for the three ways of picking 50 drugs, split into
    shortages first posted 2022-2023 and 2024-2026, with a 95% Wilson range on each bar.
    Answers the skeptic's "Couldn't 4 or 5 just be luck?"
A2  "Who makes the 12 controlled injectables": number of companies holding an FDA application
    for each controlled injectable on the market today, with Hikma marked.
    Answers the executive's "If one big supplier has a problem, how much of this list goes down?"
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import network_wk7
from .chart import BLUE, GREY, GRID, INK, INK2, ORANGE, SURFACE, style
from .config import OUT, SEED
from .method import load_split, periods, rule_score, top_hits
from .stats import wilson

APPROACHES = [("Fewest makers first", lambda te: -te.n_mfr.values, GREY),
              ("50 picked at random", lambda te: np.zeros(len(te)), GREY),
              ("Injectables first,\ncontrolled on top", rule_score, BLUE)]


def slide_a1():
    rng = np.random.default_rng(SEED)
    _, te = load_split(keep_later_negatives=True)
    y = te.y.values
    rows = []
    for pname, m in periods(te):
        for name, f, _ in APPROACHES:
            h = top_hits(f(te)[m], y[m], rng)
            lo, hi = wilson(round(h), 50)
            rows.append(dict(period=pname, approach=name.replace("\n", " "), shortages=int(y[m].sum()),
                             hits=round(h, 2), lo=round(lo * 50, 2), hi=round(hi * 50, 2)))
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "final_A1_two_periods.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), dpi=200, sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, pname in zip(axes, r.period.unique()):
        style(ax)
        sub = r[r.period == pname].reset_index(drop=True)
        for i, (name, _, col) in enumerate(APPROACHES):
            h, lo, hi = sub.loc[i, ["hits", "lo", "hi"]]
            ax.bar(i, h, width=0.55, color=col, zorder=3)
            ax.errorbar(i, h, yerr=[[max(h - lo, 0)], [max(hi - h, 0)]], color=INK2, capsize=5, lw=1.1, zorder=4)
            ax.text(i + 0.31, max(h, 0.3), "0" if h == 0 else f"{h:.1f}", va="center", ha="left", fontsize=12, fontweight="bold", color=INK)
        ax.set_xticks(range(3))
        ax.set_xticklabels([a[0] for a in APPROACHES], fontsize=9, color=INK)
        ax.set_title(f"Shortages first posted {pname} ({int(sub.shortages[0])} in all)", fontsize=10, color=INK, loc="left")
    axes[0].set_ylabel("Shortages a 50-drug list would have covered", fontsize=9, color=INK2)
    axes[0].set_ylim(0, 10)
    fig.suptitle("A1 · Same test, two periods: the injectable list came out ahead in both",
                 x=0.06, ha="left", fontsize=12.5, fontweight="bold", color=INK, y=0.97)
    fig.text(0.06, 0.015, "Back-test on 1,348 generic drugs on the market 12/31/2021, using only what was known then. "
             "Bars: 95% range (Wilson) on hits out of 50 picks; ties broken at random, 500 draws.",
             fontsize=7, color=INK2)
    fig.subplots_adjust(top=0.82, bottom=0.16, left=0.08, right=0.98, wspace=0.12)
    fig.savefig(OUT / "final_A1_two_periods.png", facecolor=SURFACE)
    plt.close(fig)
    print(r.to_string(index=False))
    print("saved final_A1_two_periods.png / .csv")


def slide_a2():
    ctl = network_wk7.build()["drugs"]
    ctl = ctl[ctl.controlled.eq(1)].copy()
    ctl["drug"] = ctl.index.str.split(" |", regex=False).str[0].str.title()
    ctl = ctl.sort_values(["n_makers", "drug"], ascending=[True, False])
    ctl[["drug", "n_makers", "hikma", "discontinuation_notice", "makers"]].to_csv(OUT / "final_A2_controlled_makers.csv", index=False)

    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=200)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    cols = [ORANGE if h else BLUE for h in ctl.hikma]
    ax.barh(range(len(ctl)), ctl.n_makers, color=cols, height=0.62, zorder=3)
    for i, (n, h, tbd) in enumerate(zip(ctl.n_makers, ctl.hikma, ctl.discontinuation_notice)):
        note = f"{n}" + ("  incl. Hikma" if h else "") + ("  (discontinuation notice)" if tbd else "")
        ax.text(n + 0.2, i, note, va="center", fontsize=8.5, color=INK)
    ax.set_yticks(range(len(ctl)))
    ax.set_yticklabels(ctl.drug, fontsize=9, color=INK)
    ax.axvline(2.5, color=INK2, lw=0.8, ls="--", zorder=2)
    ax.text(2.6, -0.75, "2 or fewer makers to the left of the line", fontsize=7.5, color=INK2, va="center")
    ax.set_xlim(0, ctl.n_makers.max() + 5)
    ax.set_ylim(-1.1, len(ctl) - 0.5)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0, labelsize=8.5)
    ax.set_xlabel("Companies holding an FDA application (Drugs@FDA sponsor)", fontsize=9, color=INK2)
    n_h = int(ctl.hikma.sum())
    only_h = int((ctl.hikma.eq(1) & ctl.n_makers.eq(1)).sum())
    fig.suptitle(f"A2 · Who makes the 12 controlled injectables: Hikma is behind {n_h} of 12,\n"
                 f"but {'none' if only_h == 0 else only_h} of them {'depends' if only_h <= 1 else 'depend'} on Hikma alone",
                 x=0.04, ha="left", fontsize=12.5, fontweight="bold", color=INK, y=0.98)
    fig.text(0.04, 0.01, "Generic injectables on the market 10/25/2026, not in a shortage. Orange = a Hikma company (U.S. or Portugal)\n"
             "holds an application. Source: FDA NDC Directory, Drugs@FDA.", fontsize=7, color=INK2)
    fig.subplots_adjust(top=0.84, bottom=0.15, left=0.2, right=0.97)
    fig.savefig(OUT / "final_A2_controlled_makers.png", facecolor=SURFACE)
    plt.close(fig)
    print(ctl[["drug", "n_makers", "hikma", "discontinuation_notice"]].to_string(index=False))
    print("saved final_A2_controlled_makers.png / .csv")


def main():
    print("--- A1: Couldn't 4 or 5 just be luck?")
    slide_a1()
    print("\n--- A2: If one big supplier has a problem, how much of this list goes down?")
    slide_a2()


if __name__ == "__main__":
    main()
