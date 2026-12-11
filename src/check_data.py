"""Week 2: check that all nine files loaded completely and test how they join.
    python -m src.check_data
"""
import pandas as pd

from . import load
from .config import RAW


def lines(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f) - 1


def main():
    print("== SHORTAGES (the label)")
    s = load.read_shortages()
    print(f"  {s.shape[0]} rows x {s.shape[1]} cols | status: {s.status.value_counts().to_dict()}")
    print(f"  posted {s.post.min().date()} to {s.post.max().date()} | posts by year: "
          f"{s.post.dt.year.value_counts().sort_index().to_dict()}")
    print(f"  rows with the placeholder date 01/01/2012: {int((s.post == '2012-01-01').sum())}")
    dup = s.package_ndc.duplicated(keep=False)
    print(f"  package NDCs listed twice: {s.package_ndc[dup].nunique()} ({int(dup.sum())} rows)")
    miss = s["openfda.manufacturer_name"].isna()      # whole openfda block empty
    by_status = {k: round(float(v), 3) for k, v in miss.groupby(s.status).mean().items()}
    print(f"  openfda block empty: {miss.mean():.1%} | by status: {by_status}")

    print("\n== NDC DIRECTORY (drugs, makers, market dates)")
    nd = {}
    for name, rel in [("product", "ndc/product.txt"), ("package", "ndc/package.txt"),
                      ("product_excluded", "ndc/excluded/Products_excluded.txt"),
                      ("package_excluded", "ndc/excluded/Packages_excluded.txt")]:
        nd[name] = load.read_ndc(name)
        print(f"  {name:17s} {len(nd[name]):7d} rows of {lines(RAW / rel):7d} lines | {nd[name].shape[1]} cols")
    pe = nd["product_excluded"]
    print("  excluded products, share filled:",
          {c: round(float(pe[c].notna().mean()), 3) for c in ["NONPROPRIETARYNAME", "DOSAGEFORMNAME", "SUBSTANCENAME",
                                                        "ENDMARKETINGDATE", "LISTING_RECORD_CERTIFIED_THROUGH"]})

    print("\n== NADAC (price)")
    nadac = {y: load.read_nadac(y) for y in [2019, 2020, 2021]}
    for y, df in nadac.items():
        asof = pd.to_datetime(df.as_of_date, errors="coerce")
        print(f"  {y}: {len(df):8d} rows | {asof.nunique()} weekly releases | price missing {df.price.isna().sum()}")

    print("\n== RECALLS")
    j = load.read_recalls()
    rec = j["results"]
    r = [x for x in rec if "20190101" <= x.get("recall_initiation_date", "") <= "20211231"]
    has = sum(bool(x.get("openfda", {}).get("product_ndc")) for x in r)
    print(f"  {len(rec)} recalls loaded (file says {j['meta']['results']['total']}) | 2019-2021: {len(r)}, "
          f"with an openfda NDC: {has}")

    print("\n== JOINS")
    cur_prod = set(nd["product"].PRODUCTNDC)
    all_prod = cur_prod | set(pe.PRODUCTNDC)
    print(f"  shortage rows -> NDC product: current file only {s.prod_ndc.isin(cur_prod).mean():.1%}, "
          f"with excluded {s.prod_ndc.isin(all_prod).mean():.1%}")
    cur_pk = set(nd["package"].NDCPACKAGECODE.map(load.to11))
    all_pk = cur_pk | set(nd["package_excluded"].NDCPACKAGECODE.map(load.to11))
    n21 = nadac[2021].ndc.drop_duplicates()
    print(f"  NADAC 2021 codes -> NDC package: current only {n21.isin(cur_pk).mean():.1%}, "
          f"with excluded {n21.isin(all_pk).mean():.1%}")


if __name__ == "__main__":
    main()
