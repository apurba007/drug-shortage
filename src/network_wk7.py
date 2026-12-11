"""Week 7: the company-drug network for today's injectables, using FDA's own application holders.

    python -m src.network_wk7

Builds the network for generic injectables on the market on the data date that are not already
short: one link per (company, drug) where the company holds an FDA application for that drug.
The Week 6 first pass treated the labeler that listed an application most often in the NDC
Directory as its holder, which let relabelers such as HealthFirst win the count. Here the holder
is the sponsor named in Drugs@FDA (Applications.txt), the company the application was approved
to. Applications missing from Drugs@FDA fall back to the most frequent NDC labeler.

Needs <data>/raw/drugsatfda/Applications.txt (downloaded automatically the first time).
"""
import io
import urllib.request
import zipfile

import pandas as pd

from . import build_table
from .config import OUT, RAW
from .recommend import DATA_DATE

HIKMA = ("HIKMA", "HIKMA FARMACEUTICA")      # Hikma's U.S. and Portugal companies
DRUGSATFDA_URL = "https://www.fda.gov/media/89850/download"


def get_drugsatfda():
    """Download and unzip Drugs@FDA the first time it is needed."""
    path = RAW / "drugsatfda" / "Applications.txt"
    if not path.exists():
        print(f"downloading Drugs@FDA from {DRUGSATFDA_URL} ...")
        req = urllib.request.Request(DRUGSATFDA_URL, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=120).read()
        path.parent.mkdir(parents=True, exist_ok=True)
        zipfile.ZipFile(io.BytesIO(data)).extractall(path.parent)
    return path


def sponsors():
    a = pd.read_csv(get_drugsatfda(), sep="\t", dtype=str, encoding="latin-1")
    a["APPLICATIONNUMBER"] = a.ApplType.str.strip() + a.ApplNo.str.strip().str.zfill(6)
    return a.set_index("APPLICATIONNUMBER").SponsorName.str.strip()


def build():
    """Today's generic injectables that are not short, linked to the companies holding their applications."""
    u = build_table.product_universe()
    allp, cur = u["allp"], u["cur"]
    m = allp[build_table.on_market(allp, DATA_DATE) & allp.key.str.endswith("| injectable")].copy()
    m = m[m.key.isin(set(m.loc[m.MARKETINGCATEGORYNAME.eq("ANDA"), "key"]))]       # generic drugs only
    sh = build_table.shortage_keys(u["prod_key"])
    m = m[~m.key.isin(set(sh[sh.status.eq("Current")].key.dropna()))]
    tbd = set(sh[sh.status.eq("To Be Discontinued")].key.dropna())
    controlled = set(cur.loc[cur.DEASCHEDULE.notna(), "key"])

    apps = pd.DataFrame({"ndc_holder": m.groupby("APPLICATIONNUMBER").LABELERNAME.agg(lambda s: s.mode().iat[0])})
    apps["sponsor"] = apps.index.map(sponsors())
    apps["matched"] = apps.sponsor.notna()
    apps["holder"] = apps.sponsor.fillna(apps.ndc_holder.str.upper())

    links = m[["key", "APPLICATIONNUMBER"]].drop_duplicates()
    links["company"] = links.APPLICATIONNUMBER.map(apps.holder)
    links = links[["key", "company"]].drop_duplicates()

    drugs = links.groupby("key").company.nunique().rename("n_makers").to_frame()
    drugs["controlled"] = drugs.index.isin(controlled).astype(int)
    drugs["discontinuation_notice"] = drugs.index.isin(tbd).astype(int)
    drugs["makers"] = links.groupby("key").company.apply(lambda s: "; ".join(sorted(s)))
    drugs["hikma"] = drugs.index.isin(set(links.loc[links.company.isin(HIKMA), "key"])).astype(int)
    thin = set(drugs[drugs.n_makers <= 2].index)

    comp = links.groupby("company").key.nunique().rename("injectables").to_frame()
    comp["thin_injectables"] = links[links.key.isin(thin)].groupby("company").key.nunique()
    comp["controlled_injectables"] = links[links.key.isin(controlled)].groupby("company").key.nunique()
    comp = comp.fillna(0).astype(int).sort_values(["thin_injectables", "injectables"], ascending=False)
    hf = m[m.LABELERNAME.str.contains("HealthFirst|HF Acquisition", case=False, na=False)]
    return dict(apps=apps, links=links, drugs=drugs, comp=comp, thin=thin, healthfirst=hf)


def main():
    r = build()
    apps, links, drugs, comp, thin, hf = r["apps"], r["links"], r["drugs"], r["comp"], r["thin"], r["healthfirst"]
    print(f"applications behind today's injectables: {len(apps)}, found in Drugs@FDA: {apps.matched.sum()} "
          f"({apps.matched.mean():.0%})")
    hf_apps = hf.APPLICATIONNUMBER.unique()
    hf_sponsor = apps.loc[apps.index.isin(hf_apps), "sponsor"].str.contains("HF ACQ|HEALTHFIRST", na=False).sum()
    print(f"HealthFirst lists {len(hf_apps)} of these applications and is FDA's sponsor for {hf_sponsor}")

    print(f"\ninjectables: {len(drugs)} | companies: {len(comp)} | company-drug links: {len(links)}")
    print(f"injectables with 2 or fewer makers: {len(thin)} ({len(thin) / len(drugs):.0%}), "
          f"single maker: {(drugs.n_makers == 1).sum()}")
    ctl = drugs[drugs.controlled.eq(1)]
    print(f"controlled injectables: {len(ctl)}, with 2 or fewer makers: {(ctl.n_makers <= 2).sum()}, "
          f"with a Hikma company: {ctl.hikma.sum()}, where Hikma is the only maker: "
          f"{(ctl.hikma.eq(1) & ctl.n_makers.eq(1)).sum()}")
    print("\ncompanies behind the most thin injectables:")
    print(comp.head(10).to_string())
    hit = links[links.company.isin(comp.head(5).index) & links.key.isin(thin)].key.nunique()
    print(f"\nthe top 5 companies sit behind {hit} of the {len(thin)} thin injectables")
    print("\nwho makes each controlled injectable:")
    print(ctl.sort_values("n_makers")[["n_makers", "hikma", "makers"]].to_string())

    comp.to_csv(OUT / "wk7_companies.csv")
    drugs.drop(columns="makers").to_csv(OUT / "wk7_injectables_today.csv")
    ctl.sort_values("n_makers").to_csv(OUT / "wk7_controlled_makers.csv")
    print(f"\nsaved wk7_companies.csv, wk7_injectables_today.csv, wk7_controlled_makers.csv in {OUT}")


if __name__ == "__main__":
    main()
