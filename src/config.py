"""Paths and dates used by every step.

The raw data (~730 MB, not in git) goes in <repo>/data. `python get_data.py` downloads the frozen
snapshot the results were built from. The author's original layout, with data/ next to the repo
folder, still works. Files used:
    <data>/raw/shortages/shortages.csv
    <data>/raw/ndc/product.txt, package.txt
    <data>/raw/ndc/excluded/Products_excluded.txt, Packages_excluded.txt
    <data>/raw/nadac/nadac_2019.csv, nadac_2020.csv, nadac_2021.csv
    <data>/raw/recalls/drug-enforcement-0001-of-0001.json
    <data>/raw/drugsatfda/Applications.txt
Set the environment variable DRUG_DATA_DIR to point somewhere else.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_default = ROOT / "data"
if not (_default / "raw").exists() and (ROOT.parent / "data" / "raw").exists():
    _default = ROOT.parent / "data"            # original layout: data/ beside the repo folder
DATA = Path(os.environ.get("DRUG_DATA_DIR", _default))
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
OUT = ROOT / "output"

# The two snapshots the project uses.
#   train table: drugs on the market 12/31/2019, label = shortage posted 2020-2021
#   test table : drugs on the market 12/31/2021, label = shortage posted 2022-2026
TRAIN_YEAR = 2019
TEST_YEAR = 2021
SEED = 696


def table_path(year):
    return PROCESSED / f"drugs_{year}.csv"


for d in (PROCESSED, OUT):
    d.mkdir(parents=True, exist_ok=True)
