"""Week 5: the one number for the executive, and today's watchlist.

    python -m src.recommend

1. Holdout check (train 2019 table, test 2021 table, later shortages kept as train negatives):
   how many of the 22 new shortages each approach would have put in its top 50.
2. Short model (injectable, controlled, manufacturer count) - needs no price, so it can
   score the drugs on the market today.
3. Watchlist: the 50 highest-scoring generic drugs on the market on the data date that are
   not already in a shortage.
"""
import numpy as np
import pandas as pd

from . import build_table
from .config import OUT, SEED
from .method import firth_logit, load_split, periods, predict, rule_score, top_hits
from .stats import wilson

DATA_DATE = pd.Timestamp("2026-10-25")      # day the shortage file was pulled
SHORT = ["injectable", "controlled", "log_mfr"]


def short_features(d):
    return pd.DataFrame({"injectable": d.injectable.astype(int), "controlled": d.controlled,
                         "log_mfr": np.log1p(d.n_mfr)})


def fit_short(tr):
    X = short_features(tr)
    mu, sd = X.mean(), X.std()
    b = firth_logit(((X - mu) / sd).values, tr.y.values)
    return lambda d: predict(((short_features(d) - mu) / sd).values, b), b


def main():
    np.seterr(divide="ignore", over="ignore", invalid="ignore")
    rng = np.random.default_rng(SEED)
    tr, te = load_split(keep_later_negatives=True)
    y = te.y.values
    score_short, b = fit_short(tr)
    print("short Firth coefficients (per SD):", {k: round(float(v), 2) for k, v in zip(["const"] + SHORT, b)})
    s = {
        "Random 50 drugs": np.zeros(len(te)),
        "Fewest manufacturers first (today)": -te.n_mfr.values,
        "Injectables first, then controlled": rule_score(te),
        "Watchlist model (3 clues)": score_short(te),
    }
    print(f"\nholdout: {len(te)} drugs on the market end of 2021, {y.sum()} new shortages 2022-2026")
    rows = []
    for k, v in s.items():
        h = top_hits(v, y, rng)
        lo, hi = wilson(round(h), 50)
        rows.append(dict(approach=k, hits=h, lo=lo * 50, hi=hi * 50))
        print(f"  {k:38s} top-50 catches {h:4.1f} of {y.sum()}  (Wilson range {lo*50:.1f}-{hi*50:.1f})")
    for nm, m in periods(te):
        print(f"  {nm}: " + "  ".join(f"{k.split(' (')[0][:22]}={top_hits(v[m], y[m], rng):.1f}/{y[m].sum()}"
                                      for k, v in s.items()))
    top = te.assign(score=s["Watchlist model (3 clues)"]).sort_values("score", ascending=False).head(50)
    print("  shortages the holdout top 50 caught:", list(top[top.y == 1].drug))
    pd.DataFrame(rows).to_csv(OUT / "wk5_top50_hits.csv", index=False)

    # ---- today's watchlist
    u = build_table.product_universe()
    allp, cur = u["allp"], u["cur"]
    m = allp[build_table.on_market(allp, DATA_DATE)]
    g = m.groupby("key")
    d = pd.DataFrame({"n_mfr": g.APPLICATIONNUMBER.nunique(),
                      "n_anda": m[m.MARKETINGCATEGORYNAME.eq("ANDA")].groupby("key").APPLICATIONNUMBER.nunique()})
    d = d[d.n_anda.fillna(0) >= 1].copy()
    d["injectable"] = d.index.str.endswith("| injectable")
    d["controlled"] = d.index.isin(set(cur.loc[cur.DEASCHEDULE.notna(), "key"])).astype(int)
    sh = build_table.shortage_keys(u["prod_key"])
    d = d[~d.index.isin(set(sh[sh.status.eq("Current")].key.dropna()))].copy()
    d["risk"] = score_short(d)
    d["discontinuation_notice"] = d.index.isin(set(sh[sh.status.eq("To Be Discontinued")].key.dropna())).astype(int)
    w = d.sort_values(["risk", "n_mfr"], ascending=[False, True]).head(50).copy()
    w.insert(0, "rank", range(1, 51))
    w.index.name = "drug"
    w[["rank", "risk", "n_mfr", "injectable", "controlled", "discontinuation_notice"]].to_csv(OUT / "wk5_watchlist_today.csv")
    print(f"\ntoday ({DATA_DATE.date()}): {len(d)} generic drugs on the market and not short; watchlist saved")
    print(f"  watchlist: {int(w.injectable.sum())} injectables, {int(w.controlled.sum())} controlled, "
          f"{int((w.injectable & w.controlled.eq(1)).sum())} both; with a discontinuation notice: {int(w.discontinuation_notice.sum())}")
    inj = d[d.injectable]
    print(f"  injectables on the market and not short: {len(inj)}, controlled: {int(inj.controlled.sum())}, "
          f"with a discontinuation notice: {int(inj.discontinuation_notice.sum())}")
    print("  controlled injectables:", sorted(k.split(" |")[0] for k in inj[inj.controlled.eq(1)].index))


if __name__ == "__main__":
    main()
