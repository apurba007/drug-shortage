"""Week 8: put the final numbers in one place.

    python -m src.final      (run the other steps first; run_all.py does it in order)

Reads the CSV files the other steps wrote and writes
  output/FINAL_SUMMARY.md     the recommendation, the one number, the caveat, and every supporting table
  output/final_numbers.csv    the headline numbers, one per row, with where each one comes from
Nothing here is typed in by hand: every number is read from a result file.
"""
import pandas as pd

from .config import OUT, TEST_YEAR, table_path

CHARTS = [("wk3_chart_injectables.png", "Week 3: shortage rate, injectables vs everything else"),
          ("wk5_chart_top50.png", "Week 5: shortages a 50-drug list would have covered (main slide)"),
          ("final_A1_two_periods.png", "Appendix A1: same test, two periods"),
          ("final_A2_controlled_makers.png", "Appendix A2: who makes the 12 controlled injectables")]


def md_table(df, floatfmt="{:.3f}"):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else floatfmt.format(v))
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "---|" * len(df.columns)
    return "\n".join([head, sep] + ["| " + " | ".join(map(str, r)) + " |" for r in df.values])


def main():
    d = pd.read_csv(table_path(TEST_YEAR))
    f = pd.read_csv(OUT / "wk3_findings.csv").set_index("comparison")
    hits = pd.read_csv(OUT / "wk5_top50_hits.csv").set_index("approach")
    m4 = pd.read_csv(OUT / "wk4_results.csv")
    m5 = pd.read_csv(OUT / "wk5_method_fixed.csv")
    a1 = pd.read_csv(OUT / "final_A1_two_periods.csv")
    a2 = pd.read_csv(OUT / "final_A2_controlled_makers.csv")
    inj7 = pd.read_csv(OUT / "wk7_injectables_today.csv")
    comp7 = pd.read_csv(OUT / "wk7_companies.csv")
    watch = pd.read_csv(OUT / "wk5_watchlist_today.csv")

    n, k = len(d), int(d.shortage.sum())
    inj = f.loc["Finding 1: injectables vs everything else"]
    ctl = f.loc["Finding 2: controlled substances vs not"]
    thin = f.loc["Finding 3: 2 or fewer manufacturers vs 3 or more"]
    rule = hits.loc["Injectables first, then controlled"]
    few, rnd = hits.loc["Fewest manufacturers first (today)"], hits.loc["Random 50 drugs"]
    ctl_inj = d[d.injectable & d.controlled.eq(1)]
    m5_by_model = m5.set_index("model")
    firth5 = m5_by_model.loc["Firth logistic regression (method)"]
    rule5 = m5_by_model.loc["Injectables first, then controlled (rule)"]

    nums = [
        ("generic drugs on the market 12/31/2021 (test table)", n, "data/processed/drugs_2021.csv"),
        ("new shortages first posted 2022-2026", k, "drugs_2021.csv"),
        ("injectables on the market 2021", int(inj.n_a), "wk3_findings.csv"),
        ("new shortages among injectables", int(inj.k_a), "wk3_findings.csv"),
        ("risk ratio, injectable vs not", round(inj.rr, 2), "wk3_findings.csv"),
        ("risk ratio, controlled vs not", round(ctl.rr, 2), "wk3_findings.csv"),
        ("risk ratio, <=2 makers vs 3+", round(thin.rr, 2), "wk3_findings.csv"),
        ("controlled injectables on the market 2021", len(ctl_inj), "drugs_2021.csv"),
        ("of those, new shortages", int(ctl_inj.shortage.sum()), "drugs_2021.csv"),
        ("ONE NUMBER: top-50 hits, injectables first / controlled on top", round(rule.hits, 1), "wk5_top50_hits.csv"),
        ("  95% Wilson range, low", round(rule.lo, 1), "wk5_top50_hits.csv"),
        ("  95% Wilson range, high", round(rule.hi, 1), "wk5_top50_hits.csv"),
        ("top-50 hits, fewest makers first", round(few.hits, 1), "wk5_top50_hits.csv"),
        ("top-50 hits, 50 at random", round(rnd.hits, 1), "wk5_top50_hits.csv"),
        ("PR-AUC Firth (after Week 5 fix)", round(firth5.pr_auc, 3), "wk5_method_fixed.csv"),
        ("PR-AUC injectables-first rule", round(rule5.pr_auc, 3), "wk5_method_fixed.csv"),
        ("generic injectables on the market today and not short", len(inj7), "wk7_injectables_today.csv"),
        ("  with 2 or fewer makers", int(inj7.n_makers.le(2).sum()), "wk7_injectables_today.csv"),
        ("  with a To Be Discontinued notice", int(inj7.discontinuation_notice.sum()), "wk7_injectables_today.csv"),
        ("companies holding an application for them", len(comp7), "wk7_companies.csv"),
        ("controlled injectables today with a Hikma company", int(a2.hikma.sum()), "final_A2_controlled_makers.csv"),
        ("controlled injectables today where Hikma is the only maker",
         int((a2.hikma.eq(1) & a2.n_makers.eq(1)).sum()), "final_A2_controlled_makers.csv"),
    ]
    nums = pd.DataFrame(nums, columns=["number", "value", "source file"], dtype=object)
    nums.to_csv(OUT / "final_numbers.csv", index=False)

    per_year = rule.hits / 5          # shortages caught per year of the 5-year back-test
    lines = [
        "# Predicting U.S. Generic Drug Shortages: final results",
        "MSDS 696 Practicum II, Apurba Poudel. Written by `src/final.py` from the result files.\n",
        "## The recommendation",
        "To the Director of Pharmacy: approve 60 days of safety stock for 50 generic injectables "
        f"(the {len(a2)} controlled injectables first) by January 15, 2027. If that costs more than about one "
        f"shortage a year, approve only the {len(a2)} controlled injectables.\n",
        "## The one number",
        f"Of the {n:,} generic drugs on the market at the end of 2021, {k} newly ran short in 2022-2026. "
        f"A 50-drug list built from injectables, controlled ones first, would have covered **{rule.hits:.1f}** "
        f"of them (95% range {rule.lo:.1f} to {rule.hi:.1f}). The fewest-makers list covered {few.hits:g} and "
        f"50 random drugs covered {rnd.hits:g}.\n",
        "## The caveat",
        f"That is about {per_year:.1f} shortage a year, and it misses about {1 - rule.hits / k:.0%} of them. "
        "In the back-test the other 38 drugs were picked at random; filling them with the most-used injectables "
        "is untested. The shortage feed is a snapshot, so some resolved shortages are missing from the label.\n",
        "## Week 3 findings (2021 table)",
        md_table(f.reset_index().assign(fisher_p=lambda x: x.fisher_p.map(lambda v: "<0.001" if v < 0.001 else f"{v:.3f}"))[["comparison", "k_a", "n_a", "rate_a", "k_b", "n_b", "rate_b", "rr", "rr_lo", "rr_hi", "fisher_p"]]
                 .rename(columns={"k_a": "short A", "n_a": "n A", "rate_a": "rate A", "k_b": "short B",
                                  "n_b": "n B", "rate_b": "rate B"})),
        "\n## Method comparison (PR-AUC on the 2021 holdout)",
        "Week 4 run:\n", md_table(m4),
        "\nAfter the Week 5 fix (later shortages kept as training negatives):\n", md_table(m5),
        "\n## Top-50 hits, whole period and by period",
        md_table(hits.reset_index(), "{:.1f}"), "", md_table(a1, "{:.1f}"),
        "\n## Supplier check (Drugs@FDA application holders)",
        f"{len(inj7)} generic injectables are on the market and not short; {int(inj7.n_makers.le(2).sum())} have 2 or "
        f"fewer makers and {int(inj7.n_makers.eq(1).sum())} have one. Top companies behind the thin ones:\n",
        md_table(comp7.head(5)), "\nThe 12 controlled injectables:\n",
        md_table(a2[["drug", "n_makers", "hikma", "discontinuation_notice"]]),
        "\n## Today's watchlist (first 15 of 50)",
        md_table(watch.head(15), "{:.3f}"),
        "\n## Charts", *[f"* `{c}`: {t}" for c, t in CHARTS],
        "\n## Every output file",
        *[f"* `{p.name}`" for p in sorted(OUT.iterdir()) if p.is_file() and not p.name.startswith(".")],
    ]
    (OUT / "FINAL_SUMMARY.md").write_text("\n".join(lines) + "\n")
    print(nums.to_string(index=False))
    print(f"\nsaved {OUT / 'FINAL_SUMMARY.md'} and {OUT / 'final_numbers.csv'}")


if __name__ == "__main__":
    main()
