# Predicting U.S. Generic Drug Shortages for Hospital Stockpiling Decisions

MSDS 696 Practicum II, Apurba Poudel. Final version (Week 8).

**Question.** Which generic drugs that aren't on FDA's shortage list yet look like the ones that went short, so a
hospital Director of Pharmacy can decide what to stockpile?

**Recommendation.** A yes or no by January 15, 2027, on 60 days of safety stock for 50 generic injectables, with the
12 controlled injectables first. If that costs more than about one shortage a year, approve only the 12.

**The one number.** Of 1,348 generic drugs on the market at the end of 2021, 22 newly ran short in 2022-2026. A
50-drug list built from injectables, controlled ones first, would have covered 4.5 of them (95% range 1.6 to 9.4).
The usual fewest-makers list covered 0, and 50 random drugs covered 0.8.

**The caveat.** That is about one shortage a year, and the list misses about 4 in 5. In the back-test the other 38
drugs were picked at random; filling them with the most-used injectables is untested.

## Reproduce the results

You need Python 3.9 to 3.12, git, and about 1 GB of free disk. The results were produced with Python 3.9.6 on macOS.

```bash
git clone https://github.com/apurba007/drug-shortage.git
cd drug-shortage
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python get_data.py                     # downloads the frozen raw data (~100 MB) into data/
python run_all.py                      # every step, Week 2 to Week 8 (under a minute)
python make_notebook.py                # optional: notebook + HTML with every output
```

**Check that you got the same numbers.** `output/` in this repo holds the published results, and the run overwrites
it. Afterwards,

```bash
git status --short
```

should list only `output/run_log.txt` (it has timestamps, run times and your folder path) and, if you ran
`make_notebook.py`, the two notebook files. Every CSV and `FINAL_SUMMARY.md` should be unchanged. On a different
operating system the chart PNGs may also show as changed because fonts render differently; the numbers don't change.
This check was run on a fresh clone in a new virtual environment: every CSV, `FINAL_SUMMARY.md` and chart came out
identical. The headline numbers are
in `output/FINAL_SUMMARY.md` and `output/final_numbers.csv`.

**Why a data snapshot?** FDA's shortage list, NDC Directory and Drugs@FDA change daily, so pulling them fresh gives
slightly different numbers. `get_data.py` downloads the exact files the results were built from (pulled 10/25/2026;
Drugs@FDA dated 12/01/2026) from this repo's
[data release](https://github.com/apurba007/drug-shortage/releases/tag/data-2026-10-25) and checks the checksum. All
of it is public U.S. government data. The original sources are FDA drug shortages (openFDA), the FDA NDC Directory
with its excluded-products file, CMS NADAC (2019-2021), openFDA drug recalls and Drugs@FDA.

Other ways to run:

```bash
python run_all.py --skip-check --skip-build    # just the analysis, once the drug tables in data/processed exist
python -m src.findings                         # any single step, e.g. src.findings or src.appendix
DRUG_DATA_DIR=/path/to/data python run_all.py  # data kept somewhere else
```

## Folder layout

```
drug-shortage/
├── get_data.py                        downloads the raw-data snapshot into data/
├── run_all.py                         runs every step in order and logs it
├── make_notebook.py                   builds drug_shortage_analysis.ipynb (+ .html) with all outputs
├── data/                              not in git: created by get_data.py and run_all.py
│   ├── raw/
│   │   ├── shortages/shortages.csv                       FDA drug shortages (openFDA)
│   │   ├── ndc/product.txt, package.txt                  NDC Directory, current
│   │   ├── ndc/excluded/Products_excluded.txt, ...       NDC Directory, excluded (left the market)
│   │   ├── nadac/nadac_2019.csv ... nadac_2021.csv       NADAC prices
│   │   ├── recalls/drug-enforcement-0001-of-0001.json    openFDA recalls
│   │   └── drugsatfda/Applications.txt                   Drugs@FDA application sponsors (Week 7)
│   └── processed/drugs_2019.csv, drugs_2021.csv          drug tables written by the code
├── src/
│   ├── config.py          paths, snapshot years, random seed
│   ├── load.py            readers for the raw files + 10-to-11-digit NDC converter
│   ├── drugs.py           how a product becomes a drug (ingredient + form group)
│   ├── stats.py           Wilson interval, risk ratio, Fisher test
│   ├── check_data.py      Week 2: did every file load, how do the files join
│   ├── build_table.py     Week 3: one row per generic drug at a cutoff date
│   ├── findings.py        Week 3: floor analysis (Three Things Card)
│   ├── chart.py           Week 3: chart for the biggest finding (+ the style every chart shares)
│   ├── method.py          Week 4-5: Firth vs gradient boosting vs baselines (+ leak fix), top-50 helpers
│   ├── recommend.py       Week 5: the one number and today's watchlist
│   ├── chart_wk5.py       Week 5: main slide chart
│   ├── network_wk7.py     Week 7: supplier network with Drugs@FDA holders + discontinuation notices
│   ├── appendix.py        Week 7-8: appendix slides A1 (two periods) and A2 (who makes the 12)
│   └── final.py           Week 8: FINAL_SUMMARY.md and final_numbers.csv
├── output/                the published results: every result file, chart and log
├── requirements.txt       exact package versions
└── drug_shortage_analysis.ipynb / .html   notebook with every output
```

## Outputs

| File | What it is |
|---|---|
| `run_log.txt` | everything `run_all.py` printed |
| `FINAL_SUMMARY.md`, `final_numbers.csv` | the recommendation, the one number, the caveat and every supporting table |
| `wk3_findings.csv`, `wk3_chart_injectables.png` | floor analysis and its chart |
| `wk4_results.csv`, `wk4_top50_holdout.csv` | Week 4 method comparison |
| `wk5_method_fixed.csv`, `wk5_top50_holdout_fixed.csv` | the same after the leak fix |
| `wk5_top50_hits.csv`, `wk5_chart_top50.png` | the one number and the main slide |
| `wk5_watchlist_today.csv` | today's 50 highest-risk generic drugs |
| `wk7_companies.csv`, `wk7_injectables_today.csv`, `wk7_controlled_makers.csv` | supplier network (Drugs@FDA holders) |
| `final_A1_two_periods.*`, `final_A2_controlled_makers.*` | appendix slides A1 and A2 |

## Design

* **One row = one generic drug**, active ingredient + form group, with at least one generic (ANDA) product on the
  market on 12/31 of the snapshot year. Salt names are merged.
* **Every feature is frozen at the cutoff.** The label comes only from shortages first posted after it. Drugs already
  short at the cutoff are dropped.
* **Two snapshots:** 2019 table (train, shortages posted 2020-2021) and 2021 table (test, shortages posted 2022-2026).
* **Leak fix (Week 5):** training drugs whose shortage started in 2022 or later stay in training as negatives.
* **Makers (Week 7):** a company counts as a maker if Drugs@FDA names it as the sponsor of an application on the
  market. Relabelers such as HealthFirst no longer count (the Week 6 first pass used the most frequent NDC labeler
  and let them in; that version was retired once Week 7 replaced it).

## Results

**Floor analysis, 2021 table (1,348 drugs, 22 shortages):** injectable vs other 4.7% vs 0.8%, risk ratio 6.2
(2.6-14.6); controlled vs not 6.0% vs 1.2%, risk ratio 5.0; 2 or fewer makers vs 3+ 1.3% vs 1.8%, risk ratio 0.75
(no difference).

**Method (PR-AUC on the 2021 holdout, after the leak fix):** Firth 0.086, injectables-first rule 0.069, gradient
boosting 0.062, form lookup 0.034, overall rate 0.016, fewest makers first 0.014. Margin about +/-0.027. Firth beats
the lookup table but ties the rule, so the recommendation uses the simpler rule.

**By period (top-50 hits):** 2022-2023, 3.3 of 18 for the injectable list vs 0 fewest makers and 0.7 random;
2024-2026, 1.3 of 4 vs 0 and 0.2.

**Suppliers today:** 315 generic injectables on the market and not short, 87 with 2 or fewer makers, 47 with a
discontinuation notice. Hikma holds approvals for 8 of the 12 controlled injectables, but none depends on Hikma alone.

## Known limits

* The shortage feed is a snapshot: FDA removes resolved shortages, so some negatives are really positives.
* 22 shortages is a small sample, so every range is wide.
* No hospital usage or prices, so the cost side of the caveat can't be computed here.
* 1,593 excluded-file products on the market at the end of 2021 couldn't be matched to a drug, so some maker counts
  are a little low.
