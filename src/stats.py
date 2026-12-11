"""Small statistics helpers: Wilson interval, risk ratio, Fisher test."""
import numpy as np
from scipy.stats import fisher_exact, norm


def wilson(k, n, conf=0.95):
    """Wilson score interval for a proportion k/n (better than +/-1.96*SE for small rates)."""
    if n == 0:
        return np.nan, np.nan
    z = norm.ppf(1 - (1 - conf) / 2)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def compare(mask, y, label_a, label_b):
    """Rate in group A vs group B: Wilson CIs, risk ratio with log-method CI, Fisher's exact p (printed and returned)."""
    mask = np.asarray(mask, bool)
    y = np.asarray(y)
    ka, na = int(y[mask].sum()), int(mask.sum())
    kb, nb = int(y[~mask].sum()), int((~mask).sum())
    pa, pb = ka / na, kb / nb
    rr = pa / pb if pb > 0 else np.inf
    if ka and kb:
        se = np.sqrt(1 / ka - 1 / na + 1 / kb - 1 / nb)
        rlo, rhi = np.exp(np.log(rr) - 1.96 * se), np.exp(np.log(rr) + 1.96 * se)
    else:
        rlo = rhi = np.nan
    p = fisher_exact([[ka, na - ka], [kb, nb - kb]])[1]
    for lab, k, n, r in [(label_a, ka, na, pa), (label_b, kb, nb, pb)]:
        lo, hi = wilson(k, n)
        print(f"  {lab:28s} {k:3d}/{n:5d} = {r:6.2%}  Wilson 95% [{lo:.2%}, {hi:.2%}]  (1/sqrt(n) = +/-{1/np.sqrt(n):.1%})")
    print(f"  risk ratio {rr:.2f} [{rlo:.2f}, {rhi:.2f}]   Fisher p = {p:.4f}")
    return dict(label_a=label_a, k_a=ka, n_a=na, rate_a=pa, label_b=label_b, k_b=kb, n_b=nb,
                rate_b=pb, rr=rr, rr_lo=rlo, rr_hi=rhi, fisher_p=p)
