"""Week 3: build the drug table for one snapshot year.

One row = one generic drug (ingredient + form group) with at least one ANDA (generic)
product on the market on 12/31/<year>. Every feature is frozen at that date.
The label comes from the FDA shortage file: a Current shortage first posted after the date.

    python -m src.build_table 2021     -> data/processed/drugs_2021.csv  (test table)
    python -m src.build_table 2019     -> data/processed/drugs_2019.csv  (train table)
"""
import functools
import json
import re
import sys

import numpy as np
import pandas as pd

from . import load
from .config import table_path
from .drugs import FORM_WORDS, form_from_name, form_from_package, form_group, norm_ing, norm_name


def _mode(s):
    return s.mode().iat[0]


@functools.lru_cache(maxsize=1)
def product_universe():
    """All Rx ANDA/NDA products from the current + excluded NDC files, each with a drug key
    and the dates it was on the market. Also returns the lookups other steps need.
    Cached, so the later steps in run_all.py don't read the large NDC files again
    (callers copy before changing anything)."""
    p = load.read_ndc("product").assign(src="cur")
    pe = load.read_ndc("product_excluded").assign(src="exc")
    a = pd.concat([p, pe], ignore_index=True)
    a = a[a.MARKETINGCATEGORYNAME.isin(["ANDA", "NDA", "NDA AUTHORIZED GENERIC"])].copy()
    for col, raw in [("sd", "STARTMARKETINGDATE"), ("ed", "ENDMARKETINGDATE"),
                     ("ct", "LISTING_RECORD_CERTIFIED_THROUGH")]:
        a[col] = pd.to_datetime(a[raw], format="%Y%m%d", errors="coerce")
    # Excluded products with no end date: use the certified-through date instead.
    a["end"] = pd.to_datetime(np.where(a.src.eq("exc") & a.ed.isna(), a.ct, a.ed))
    a["end_from_cert"] = a.src.eq("exc") & a.ed.isna()

    # Current file: it has ingredient, form and route, so the key is direct.
    cur = a[a.src.eq("cur") & a.SUBSTANCENAME.notna()].copy()
    cur["ing"] = cur.SUBSTANCENAME.map(norm_ing)
    cur["fg"] = [form_group(f, r) for f, r in zip(cur.DOSAGEFORMNAME, cur.ROUTENAME)]
    cur["key"] = cur.ing + " | " + cur.fg
    cur["rx"] = cur.PRODUCTTYPENAME.eq("HUMAN PRESCRIPTION DRUG")

    # Excluded file: ingredient and form are 0% filled. First borrow the key from the
    # same application number in the current file ...
    app_key = cur.groupby("APPLICATIONNUMBER").key.agg(_mode)
    app_rx = cur.groupby("APPLICATIONNUMBER").rx.any()
    name_ing = {}
    for nm, ing in zip(cur.PROPRIETARYNAME.str.upper(), cur.ing):
        name_ing.setdefault(nm, ing)
    known_ing = set(cur.ing)

    pk = pd.concat([load.read_ndc("package"), load.read_ndc("package_excluded")], ignore_index=True)
    pk_form = (pk.assign(fg=pk.PACKAGEDESCRIPTION.map(form_from_package)).dropna(subset=["fg"])
               .groupby("PRODUCTNDC").fg.agg(_mode))

    exc = a[a.src.eq("exc")].copy()
    exc["key"] = exc.APPLICATIONNUMBER.map(app_key)
    # ... otherwise use the product name for the ingredient and the package text for the form.
    need = exc.key.isna()
    nm = exc.loc[need, "PROPRIETARYNAME"].str.upper().str.strip()
    ing = nm.map(lambda s: norm_name(s) if norm_name(s) in known_ing else name_ing.get(s))
    fg = exc.loc[need, "PRODUCTNDC"].map(pk_form)
    suffix = (exc.loc[need, "PROPRIETARYNAME"].fillna("") + " " +
              exc.loc[need, "PROPRIETARYNAMESUFFIX"].fillna("")).str.upper()
    er = suffix.str.contains(r"\b(?:ER|XR|XL|SR|CR|CD|LA|DR|EXTENDED|DELAYED)\b")
    fg = fg.where(~(fg.eq("oral solid") & er), "oral solid ER")
    exc.loc[need, "key"] = np.where(ing.notna() & fg.notna(), ing + " | " + fg, None)
    exc["rx"] = exc.APPLICATIONNUMBER.map(lambda a: bool(app_rx.get(a, True)))  # unknown -> assume Rx

    allp = pd.concat([cur, exc], ignore_index=True)
    allp = allp[allp.rx & allp.key.notna()]

    # product NDC -> drug key, for joining shortages, NADAC and recalls
    pc = p[p.SUBSTANCENAME.notna()]
    prod_key = dict(zip(pc.PRODUCTNDC, pc.SUBSTANCENAME.map(norm_ing) + " | " +
                        pd.Series([form_group(f, r) for f, r in zip(pc.DOSAGEFORMNAME, pc.ROUTENAME)],
                                  index=pc.index)))
    prod_key.update({k: v for k, v in zip(allp.PRODUCTNDC, allp.key) if k not in prod_key})
    pk["ndc11"] = pk.NDCPACKAGECODE.map(load.to11)
    ndc11_prod = dict(zip(pk.ndc11, pk.PRODUCTNDC))
    stats = {"excluded products with no drug key (dropped)": int(exc.key.isna().sum())}
    return dict(allp=allp, cur=cur, prod_key=prod_key, ndc11_prod=ndc11_prod, stats=stats)


def on_market(df, date):
    return (df.sd <= date) & (df.end.isna() | (df.end >= date))


def shortage_keys(prod_key):
    """Give every shortage record a drug key: package NDC first, then the openfda block,
    then the shortage name itself. FDA's own name decides the form."""
    s = load.read_shortages()
    s["key"] = s.prod_ndc.map(prod_key)

    def from_openfda(v):
        try:
            for pn in json.loads(str(v).replace("'", '"')):
                if pn in prod_key:
                    return prod_key[pn]
        except Exception:
            pass
        return None

    miss = s.key.isna()
    s.loc[miss, "key"] = s.loc[miss, "openfda.product_ndc"].map(from_openfda)
    miss = s.key.isna()
    ing = s.loc[miss, "generic_name"].str.upper().str.replace(FORM_WORDS, "", regex=True).map(norm_name)
    fg = s.loc[miss, "generic_name"].map(form_from_name)
    s.loc[miss, "key"] = np.where(fg.notna() & ing.ne(""), ing + " | " + fg, None)
    name_form = s.generic_name.map(form_from_name)
    key_form = s.key.str.split(" | ", regex=False).str[1]
    fix = s.key.notna() & name_form.notna() & key_form.ne(name_form)
    s.loc[fix, "key"] = s.loc[fix, "key"].str.split(" | ", regex=False).str[0] + " | " + name_form[fix]
    return s


def build(year, u=None):
    u = u or product_universe()
    allp, cur, prod_key = u["allp"], u["cur"], u["prod_key"]
    cutoff = pd.Timestamp(f"{year}-12-31")
    prior = pd.Timestamp(f"{year - 2}-12-31")
    log = dict(u["stats"])

    m = allp[on_market(allp, cutoff)]
    m_prior = allp[on_market(allp, prior)]
    log["Rx products on the market at cutoff"] = len(m)
    log["  of which only in the excluded file"] = int(m.src.eq("exc").sum())

    g = m.groupby("key")
    d = pd.DataFrame({
        "n_mfr": g.APPLICATIONNUMBER.nunique(),           # manufacturers = FDA applications
        "n_labelers": g.LABELERNAME.nunique(),
        "n_anda": m[m.MARKETINGCATEGORYNAME.eq("ANDA")].groupby("key").APPLICATIONNUMBER.nunique(),
    })
    d["n_anda"] = d.n_anda.fillna(0).astype(int)
    d = d[d.n_anda >= 1].copy()                           # generic drugs only
    d["first_listed"] = allp.groupby("key").sd.min().reindex(d.index)
    d["n_mfr_prior"] = m_prior.groupby("key").APPLICATIONNUMBER.nunique().reindex(d.index).fillna(0).astype(int)
    apps_now = m.groupby("key").APPLICATIONNUMBER.agg(set)
    apps_prior = m_prior.groupby("key").APPLICATIONNUMBER.agg(set)
    d["mfr_exits_2y"] = [len(apps_prior.get(k, set()) - apps_now[k]) for k in d.index]
    d["controlled"] = d.index.isin(set(cur.loc[cur.DEASCHEDULE.notna(), "key"])).astype(int)
    d["ingredient"] = d.index.str.split(" | ", regex=False).str[0]
    d["form_group"] = d.index.str.split(" | ", regex=False).str[1]
    d["injectable"] = d.form_group.eq("injectable")
    d["years_listed"] = ((cutoff - d.first_listed).dt.days / 365.25).round(1)
    log["generic drugs on the market at cutoff"] = len(d)

    # ---- label
    s = shortage_keys(prod_key)
    log["shortage rows with no drug key"] = int(s.key.isna().sum())
    cs = s[s.status.eq("Current") & s.key.notna()]
    first_post = cs.groupby("key").post.min()
    later = set(first_post[first_post > cutoff].index)
    already = set(first_post[first_post <= cutoff].index)
    log["drugs already short at cutoff (dropped)"] = len(already & set(d.index))
    outside = sorted(k[:45] for k in later - set(d.index))
    log["shortage drugs posted after cutoff but not generic at cutoff"] = f"{len(outside)}, e.g. {outside[:4]}"
    d = d[~d.index.isin(already)].copy()
    d["shortage"] = d.index.isin(later).astype(int)
    d["first_post"] = first_post.reindex(d.index)
    d["shortage_names"] = cs.groupby("key").generic_name.agg(lambda v: "; ".join(sorted(set(v)))).reindex(d.index)
    d["tbd_notice"] = d.index.isin(set(s[s.status.eq("To Be Discontinued")].key.dropna())).astype(int)

    # ---- NADAC price for the cutoff year (retail pharmacy price, median per drug)
    nd = load.read_nadac(year)
    pr = nd.groupby("ndc").price.median().to_frame()
    pr["key"] = pr.index.map(u["ndc11_prod"]).map(lambda x: prod_key.get(x) if isinstance(x, str) else None)
    d["price"] = pr.dropna(subset=["key"]).groupby("key").price.median().reindex(d.index)
    d["priced"] = d.price.notna().astype(int)

    # ---- recall in the two years up to the cutoff
    lo, hi = f"{year - 2}0101", f"{year}1231"
    keys, n_rec, n_link = set(), 0, 0
    for r in load.read_recalls()["results"]:
        if not (lo <= r.get("recall_initiation_date", "") <= hi):
            continue
        n_rec += 1
        pns = set(r.get("openfda", {}).get("product_ndc", []) or [])
        pns |= {x.rsplit("-", 1)[0] for x in re.findall(r"\b\d{4,5}-\d{3,4}-\d{1,2}\b", r.get("product_description", ""))}
        ks = {prod_key[x] for x in pns if x in prod_key}
        n_link += bool(ks)
        keys |= ks
    d["recall_2y"] = d.index.isin(keys).astype(int)
    log[f"recalls {year - 2}-{year}"] = n_rec
    log["  linked to a drug"] = n_link

    d.index.name = "drug"
    d.to_csv(table_path(year))
    log["rows"] = len(d)
    log["positives (shortage posted after cutoff)"] = int(d.shortage.sum())
    return d, log


def main(years):
    u = product_universe()
    for y in years:
        _, log = build(y, u)
        print(f"\n=== drug table {y} -> {table_path(y)}")
        for k, v in log.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main([int(y) for y in sys.argv[1:]] or [2019, 2021])
