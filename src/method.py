"""Week 4: the Method Card. Firth logistic regression vs gradient boosting vs baselines.

Split by time, the way the watchlist will be used:
  train = drugs on the market 12/31/2019, label = new shortage first posted 2020-2021
  test  = drugs on the market 12/31/2021, label = new shortage first posted 2022-2026
Deciding number: PR-AUC (average precision) on the 2021 holdout.

    python -m src.method                         # reproduces the Week 4 card
    python -m src.method --keep-later-negatives  # Week 5 fix (see below)

--keep-later-negatives: the Week 4 run dropped train drugs whose shortage started in 2022
or later. That uses future information to pick the training rows. With the flag they stay
in training as negatives, which is how they looked at the end of 2019.
"""
import argparse

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import average_precision_score as AP

from .config import OUT, SEED, TEST_YEAR, TRAIN_YEAR, table_path

FEATURES = ["injectable", "controlled", "log_mfr", "unpriced", "years_listed", "lost_mfr", "recall"]


def features(d):
    return pd.DataFrame({
        "injectable": d.injectable.astype(int),
        "controlled": d.controlled,
        "log_mfr": np.log1p(d.n_mfr),
        "unpriced": 1 - d.priced,
        "years_listed": d.years_listed.fillna(d.years_listed.median()),
        "lost_mfr": (d.mfr_exits_2y > 0).astype(int),
        "recall": d.recall_2y,
    })


def firth_logit(X, y, iters=100):
    """Logistic regression with Firth's penalty (Jeffreys prior). Stays finite with rare events."""
    X = np.column_stack([np.ones(len(X)), X])
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p)
        inv = np.linalg.inv(X.T @ (X * W[:, None]))
        Xw = X * np.sqrt(W)[:, None]
        h = np.einsum("ij,jk,ik->i", Xw, inv, Xw)          # leverage
        step = inv @ (X.T @ (y - p + h * (0.5 - p)))
        b += step
        if np.max(np.abs(step)) < 1e-8:
            break
    return b


def predict(Z, b):
    """Probabilities from firth_logit coefficients (b[0] is the intercept)."""
    return 1 / (1 + np.exp(-(np.column_stack([np.ones(len(Z)), Z]) @ b)))


def rule_score(d):
    """Week 3 rule: injectables first, then controlled substances."""
    return d.injectable.astype(int).values * 2 + d.controlled.values


def top_hits(score, y, rng, n=50, reps=500):
    """Shortages caught in the top n, averaged over random tie-breaks."""
    return np.mean([y[np.lexsort((rng.random(len(score)), -score))[:n]].sum() for _ in range(reps)])


def periods(te):
    """Holdout masks by when the shortage was first posted (the other period's shortages left out)."""
    return [("2022-2023", (te.first_post.lt("2024-01-01") | te.y.eq(0)).values),
            ("2024-2026", (te.first_post.ge("2024-01-01") | te.y.eq(0)).values)]


def load_split(keep_later_negatives=False):
    tr = pd.read_csv(table_path(TRAIN_YEAR), parse_dates=["first_post"])
    te = pd.read_csv(table_path(TEST_YEAR), parse_dates=["first_post"])
    test_start = f"{TRAIN_YEAR + 3}-01-01"                 # 2022-01-01
    later = (tr.shortage == 1) & (tr.first_post >= test_start)
    tr["y"] = ((tr.shortage == 1) & ~later).astype(int)     # train label: posted 2020-2021 only
    if not keep_later_negatives:
        tr = tr[~later].copy()
    te["y"] = te.shortage
    return tr, te


def main(keep_later_negatives=False):
    # numpy 2 on Apple Silicon prints harmless divide/overflow warnings from matmul; hide them.
    np.seterr(divide="ignore", over="ignore", invalid="ignore")
    rng = np.random.default_rng(SEED)
    tr, te = load_split(keep_later_negatives)
    Xtr, Xte = features(tr), features(te)
    mu, sd = Xtr.mean(), Xtr.std()
    Ztr, Zte = ((Xtr - mu) / sd).values, ((Xte - mu) / sd).values
    ytr, yte = tr.y.values, te.y.values
    print(f"train: {len(tr)} drugs, {ytr.sum()} positives | test: {len(te)} drugs, {yte.sum()} positives"
          + ("  [later shortages kept as train negatives]" if keep_later_negatives else ""))

    b = firth_logit(Ztr, ytr)
    print("Firth coefficients (per SD):", {k: round(float(v), 2) for k, v in zip(["const"] + FEATURES, b)})
    firth = predict(Zte, b)

    gb = GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05, subsample=0.8,
                                    random_state=SEED).fit(Xtr, ytr)
    boost = gb.predict_proba(Xte)[:, 1]

    lookup = tr.groupby("form_group").y.mean()
    scores = {
        "Overall rate (no ranking)": np.full(len(te), ytr.mean()),
        "Fewest manufacturers first (today's rule)": -te.n_mfr.values + rng.uniform(0, 1e-3, len(te)),
        "Form lookup table (train rate by form)": te.form_group.map(lookup).fillna(ytr.mean()).values,
        "Firth logistic regression (method)": firth,
        "Gradient boosting (alternative)": boost,
    }
    idx = [rng.integers(0, len(te), len(te)) for _ in range(2000)]
    boot = {k: np.array([AP(yte[i], s[i]) if yte[i].sum() else np.nan for i in idx]) for k, s in scores.items()}
    # The rule has many ties, so each bootstrap draw breaks them at random.
    rule = rule_score(te)
    boot["Injectables first, then controlled (rule)"] = np.array(
        [AP(yte[i], (rule + rng.uniform(0, 1e-3, len(te)))[i]) if yte[i].sum() else np.nan for i in idx])
    scores["Injectables first, then controlled (rule)"] = rule

    print(f"\n1/sqrt(n) margin for n = {len(te)}: +/-{1 / np.sqrt(len(te)):.3f}")
    rows = []
    print(f"{'':45s} {'PR-AUC':>7s} {'95% bootstrap CI':>18s} {'top-50 hits':>12s}")
    for k, s in scores.items():
        lo, hi = np.nanpercentile(boot[k], [2.5, 97.5])
        pr, hits = AP(yte, s), top_hits(s, yte, rng)
        rows.append(dict(model=k, pr_auc=pr, ci_lo=lo, ci_hi=hi, top50_hits=hits))
        print(f"{k:45s} {pr:7.3f}   [{lo:.3f}, {hi:.3f}] {hits:8.1f} of {yte.sum()}")

    M, R, G, L = ("Firth logistic regression (method)", "Injectables first, then controlled (rule)",
                  "Gradient boosting (alternative)", "Form lookup table (train rate by form)")
    print("\nPaired bootstrap differences in PR-AUC (a tie if the CI crosses 0 or the gap is under the margin):")
    for a, c in [(M, L), (M, R), (M, G), (M, "Fewest manufacturers first (today's rule)")]:
        lo, hi = np.nanpercentile(boot[a] - boot[c], [2.5, 97.5])
        print(f"  Firth - {c[:40]:40s} {AP(yte, scores[a]) - AP(yte, scores[c]):+.3f}  [{lo:+.3f}, {hi:+.3f}]")

    print("\nBy holdout period (the other period's shortages left out):")
    for name, k in periods(te):
        print(f"  {name}: {yte[k].sum()} shortages | " +
              "  ".join(f"{n.split(' (')[0][:22]}={AP(yte[k], s[k]):.3f}" for n, s in scores.items()))

    # Week 4 run -> wk4_*.csv; Week 5 fix (later shortages kept as negatives) -> wk5_*_fixed.csv
    res, hold = (("wk5_method_fixed.csv", "wk5_top50_holdout_fixed.csv") if keep_later_negatives
                 else ("wk4_results.csv", "wk4_top50_holdout.csv"))
    pd.DataFrame(rows).to_csv(OUT / res, index=False)
    top = te.assign(score=firth).sort_values("score", ascending=False).head(50)
    top.insert(0, "rank", range(1, 51))
    top[["rank", "drug", "score", "n_mfr", "controlled", "shortage", "first_post", "shortage_names"]].to_csv(
        OUT / hold, index=False)
    print("\nShortages in Firth's top 50:")
    print(top[top.y == 1][["rank", "drug", "first_post"]].to_string(index=False))
    print(f"\nsaved {OUT / res} and {OUT / hold}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep-later-negatives", action="store_true")
    main(ap.parse_args().keep_later_negatives)
