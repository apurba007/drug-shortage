"""Download the frozen raw-data snapshot the results were built from and unpack it into data/.

    python get_data.py

FDA's shortage list, NDC Directory and Drugs@FDA change every day, so a fresh download from the
agencies gives slightly different numbers. This snapshot (pulled 10/25/2026; Drugs@FDA dated
12/01/2026) is the exact input behind every number in output/ and the slides. All files are public
U.S. government data (FDA, CMS). Uses only the Python standard library.
"""
import hashlib
import sys
import urllib.request
import zipfile

from src.config import DATA, RAW

URL = "https://github.com/apurba007/drug-shortage/releases/download/data-2026-10-25/drug_shortage_raw_data_2026-10-25.zip"
SHA256 = "3c7194e965688f6dfd4680970fe776b6515412a9459050783fea91f030235de1"
NEEDED = ["shortages/shortages.csv", "ndc/product.txt", "ndc/package.txt",
          "ndc/excluded/Products_excluded.txt", "ndc/excluded/Packages_excluded.txt",
          "nadac/nadac_2019.csv", "nadac/nadac_2020.csv", "nadac/nadac_2021.csv",
          "recalls/drug-enforcement-0001-of-0001.json", "drugsatfda/Applications.txt"]


def main():
    if all((RAW / f).exists() for f in NEEDED):
        print(f"all {len(NEEDED)} raw files already in {RAW}")
        return
    DATA.mkdir(parents=True, exist_ok=True)
    zpath = DATA / URL.rsplit("/", 1)[1]
    if not zpath.exists():
        print(f"downloading {URL}\n  -> {zpath}")

        def progress(blocks, size, total):
            done = min(blocks * size, total)
            if blocks % 1250 == 0 or done == total:          # about every 10 MB
                print(f"  {done / 1e6:4.0f} of {total / 1e6:.0f} MB", flush=True)
        urllib.request.urlretrieve(URL, zpath, progress)
    h = hashlib.sha256()
    with open(zpath, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if h.hexdigest() != SHA256:
        sys.exit(f"checksum mismatch for {zpath}; delete it and run again")
    print("checksum ok, unpacking ...")
    with zipfile.ZipFile(zpath) as z:
        z.extractall(DATA)
    missing = [f for f in NEEDED if not (RAW / f).exists()]
    if missing:
        sys.exit(f"missing after unpacking: {missing}")
    zpath.unlink()
    print(f"done: {len(NEEDED)} raw files in {RAW}")


if __name__ == "__main__":
    main()
