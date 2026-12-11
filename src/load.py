"""Readers for the nine raw files, plus the NDC format converter."""
import json
import re

import pandas as pd

from .config import RAW


def read_ndc(name):
    """FDA NDC files are tab separated, latin-1, and contain stray quote marks."""
    path = {
        "product": RAW / "ndc" / "product.txt",
        "package": RAW / "ndc" / "package.txt",
        "product_excluded": RAW / "ndc" / "excluded" / "Products_excluded.txt",
        "package_excluded": RAW / "ndc" / "excluded" / "Packages_excluded.txt",
    }[name]
    return pd.read_csv(path, sep="\t", dtype=str, encoding="latin1", quoting=3)


def read_shortages():
    s = pd.read_csv(RAW / "shortages" / "shortages.csv", dtype=str)
    s["post"] = pd.to_datetime(s.initial_posting_date, format="%m/%d/%Y")
    s["prod_ndc"] = s.package_ndc.str.rsplit("-", n=1).str[0]
    return s


def read_nadac(year):
    """NADAC 2020 uses different header spellings, so headers are normalized."""
    df = pd.read_csv(RAW / "nadac" / f"nadac_{year}.csv", dtype=str)
    df.columns = [re.sub(r"\W+", "_", c.strip().lower()) for c in df.columns]
    df["price"] = pd.to_numeric(df.nadac_per_unit, errors="coerce")
    return df


def read_recalls():
    with open(RAW / "recalls" / "drug-enforcement-0001-of-0001.json") as f:
        return json.load(f)


def to11(ndc):
    """FDA writes NDCs as 10 digits with dashes (4-4-2, 5-3-2 or 5-4-1).
    NADAC uses 11 digits with no dashes (5-4-2). Pad each part to convert."""
    parts = str(ndc).strip().split("-")
    if len(parts) == 3:
        a, b, c = parts
        return a.zfill(5) + b.zfill(4) + c.zfill(2)
    digits = re.sub(r"\D", "", str(ndc))
    return digits if len(digits) == 11 else None
