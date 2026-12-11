"""Week 3: the floor analysis and the Three Things Card.

Shortage rates by group on the 2021 table, with Wilson intervals, risk ratios and
Fisher tests, plus the other-cause checks.   python -m src.findings
"""
import pandas as pd

from .config import OUT, TEST_YEAR, table_path
from .stats import compare


def load_table(year=TEST_YEAR):
    return pd.read_csv(table_path(year), parse_dates=["first_post", "first_listed"])


def mantel_haenszel_rr(d, group, strata):
    """Risk ratio for `group` adjusted for `strata` (Mantel-Haenszel)."""
    num = den = 0.0
    for _, g in d.groupby(strata, observed=True):
        n = len(g)
        a, n1 = g[g[group]].shortage.sum(), g[group].sum()
        c, n0 = g[~g[group]].shortage.sum(), (~g[group]).sum()
        num += a * n0 / n
        den += c * n1 / n
    return num / den


def main():
    d = load_table()
    y = d.shortage
    print(f"{len(d)} generic drugs on the market 12/31/{TEST_YEAR}, {y.sum()} went into a new shortage "
          f"({y.mean():.1%})")
    rows = []

    def run(title, mask, a, b, data=d):
        print(f"\n{title}")
        r = compare(mask, data.shortage, a, b)
        r["comparison"] = title
        rows.append(r)

    run("Finding 1: injectables vs everything else", d.injectable, "injectable", "not injectable")
    oral = d.form_group.str.startswith("oral solid")   # tablets + capsules, incl. extended release
    run("  same, against oral tablets/capsules only", d[d.injectable | oral].injectable, "injectable",
        "oral tablet/capsule", d[d.injectable | oral])
    run("Finding 2: controlled substances vs not", d.controlled.eq(1), "controlled", "not controlled")
    run("Finding 3: 2 or fewer manufacturers vs 3 or more", d.n_mfr.le(2), "<=2 manufacturers", ">=3 manufacturers")
    run("  stricter cut: 1 manufacturer vs 2 or more", d.n_mfr.eq(1), "1 manufacturer", ">=2 manufacturers")
    run("Dead finding: no NADAC price vs priced", d.priced.eq(0), "no NADAC price", "priced")
    run("Didn't make the cut: lost a manufacturer in last 2 years", d.mfr_exits_2y.ge(1), ">=1 exit", "no exit")
    run("Didn't make the cut: recall in last 2 years", d.recall_2y.eq(1), "recall", "no recall")
    pr = d[d.priced.eq(1)].copy()
    q = pd.qcut(pr.price, 4, labels=False)
    run("Didn't make the cut: cheapest price quartile vs rest (priced drugs)", q.eq(0), "cheapest quartile",
        "other quartiles", pr)

    print("\n--- Other-cause check for Finding 1: manufacturer count")
    print("  share with <=2 manufacturers:", {("injectable" if k else "not injectable"): round(float(v), 3) for k, v in d.groupby("injectable").n_mfr.apply(lambda s: s.le(2).mean()).items()})
    for name, m in [("<=2 manufacturers", d.n_mfr.le(2)), (">=3 manufacturers", d.n_mfr.ge(3))]:
        run(f"  within {name}", d[m].injectable, "injectable", "not injectable", d[m])
    strata = pd.cut(d.n_mfr, [0, 1, 2, 5, 10, 999])
    print(f"  Mantel-Haenszel risk ratio adjusted for manufacturer count: {mantel_haenszel_rr(d, 'injectable', strata):.2f}")

    print("\n--- Other-cause check for Finding 2: injectables")
    run("  controlled vs not, non-injectables only", d[~d.injectable].controlled.eq(1), "controlled",
        "not controlled", d[~d.injectable])

    print("\n--- Other-cause check for Finding 3: injectables")
    run("  <=2 vs >=3 manufacturers, injectables only", d[d.injectable].n_mfr.le(2), "<=2 manufacturers",
        ">=3 manufacturers", d[d.injectable])

    print("\n--- Why the price finding died")
    print("  injectable share:", {("priced" if k else "unpriced"): round(float(v), 3) for k, v in d.groupby("priced").injectable.mean().items()})
    run("  unpriced vs priced, injectables only", d[d.injectable].priced.eq(0), "no NADAC price", "priced",
        d[d.injectable])

    print("\n--- Shortage rate by form group")
    print(d.groupby("form_group").shortage.agg(["sum", "count"]).rename(columns={"sum": "shortages", "count": "drugs"}))

    pd.DataFrame(rows).to_csv(OUT / "wk3_findings.csv", index=False)
    print(f"\nsaved {OUT / 'wk3_findings.csv'}")


if __name__ == "__main__":
    main()
