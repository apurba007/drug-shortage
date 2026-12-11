"""Writes drug_shortage_analysis.ipynb, runs it, and saves an HTML copy with every output.

    python make_notebook.py            # write + run + export (a minute or two)
    python make_notebook.py --no-run   # only write the notebook
"""
import subprocess
import sys

import nbformat as nbf

nb = nbf.v4.new_notebook()
M, C = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell


def show(png, width=760):
    return C(f'Image(str(config.OUT / "{png}"), width={width})')


nb.cells = [
    M("""# Predicting U.S. Generic Drug Shortages for Hospital Stockpiling Decisions
MSDS 696 Practicum II · Apurba Poudel · final version (Week 8)

**Ask.** A yes or no from the Director of Pharmacy by January 15, 2027, on 60 days of safety stock for
50 generic injectables, with the 12 controlled injectables first. If that costs more than about one shortage
a year, approve only the 12.

This notebook runs the whole project from the raw files to the final numbers. Each cell calls one step in
`src/`, so the notebook and `python run_all.py` give the same results. Raw data is read from `../data/raw`
(set `DRUG_DATA_DIR` to change it)."""),
    C("""import os, sys, warnings
sys.path.insert(0, os.getcwd())
warnings.filterwarnings("ignore")
import pandas as pd
from IPython.display import Image, Markdown, display
from src import (config, check_data, build_table, findings, chart, method, recommend, chart_wk5,
                 network_wk7, appendix, final)
print("data folder:", config.RAW)
print("outputs   :", config.OUT)"""),

    M("""## Week 2 · Check the data
Did all the files load completely, and how well do they join? Two numbers shaped the project:
shortage rows match the NDC Directory 99.7% only once the **excluded** files are added, and only 19 of 1,611
shortage rows are Resolved (the feed is a snapshot, not a history)."""),
    C("check_data.main()"),

    M("""## Week 3 · Build the drug tables
One row per generic drug (ingredient + form group) on the market at 12/31 of the year, with every feature
frozen at that date. 2021 is the test table, 2019 the training table. This step takes about 15 seconds."""),
    C("build_table.main([2019, 2021])"),
    C("""d = findings.load_table(2021)
print(d.shape)
d.head()"""),

    M("""## Week 3 · Floor analysis (Three Things Card)
Shortage rates by group with Wilson intervals, risk ratios and Fisher tests, plus the other-cause checks.
Injectables and controlled substances held up. Having few manufacturers did not."""),
    C("findings.main()"),
    C("chart.main()"), show("wk3_chart_injectables.png", 680),

    M("""## Week 4 · Method Card
Train on the 2019 table (shortages posted 2020-2021), test on the 2021 table (shortages posted 2022-2026).
Deciding number: PR-AUC. Firth logistic regression vs gradient boosting vs four baselines."""),
    C("method.main(keep_later_negatives=False)"),

    M("""## Week 5 · Leak fix, the one number, and today's watchlist
The Week 4 run dropped training drugs whose shortage started in 2022 or later, which used future information.
The fixed run keeps them as negatives, the way they looked at the end of 2019. Firth still ties the simple
rule, so the recommendation uses the rule: injectables first, controlled on top."""),
    C("method.main(keep_later_negatives=True)"),
    C("recommend.main()"),
    C("chart_wk5.main()"), show("wk5_chart_top50.png"),
    C('pd.read_csv(config.OUT / "wk5_watchlist_today.csv").head(20)'),

    M("""## Week 7 · Supplier network with FDA's own application holders
Who makes today's generic injectables, and which have a discontinuation notice. The Week 6 first pass counted
the company that listed each FDA application most often in the NDC Directory, which let a relabeler
(HealthFirst) into the top five. Drugs@FDA names the sponsor of every application; using it removes HealthFirst
and changes the Hikma finding: Hikma holds approvals for 8 of the 12 controlled injectables, but none of them
depends on Hikma alone. (The file downloads automatically the first time.)"""),
    C("network_wk7.main()"),

    M("""## Weeks 7-8 · Appendix slides from the question bank
* **A1** answers the skeptic's "Couldn't 4 or 5 just be luck?": the same test split into 2022-2023 and 2024-2026.
* **A2** answers the executive's "If one big supplier has a problem, how much of this list goes down with it?\""""),
    C("appendix.main()"),
    show("final_A1_two_periods.png"), show("final_A2_controlled_makers.png", 700),

    M("""## Week 8 · Final summary
Every number below is read from the result files above, not typed in by hand."""),
    C("final.main()"),
    C('display(Markdown((config.OUT / "FINAL_SUMMARY.md").read_text()))'),
]
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "drug_shortage_analysis.ipynb")
print("wrote drug_shortage_analysis.ipynb")

if "--no-run" not in sys.argv:
    print("running the notebook ...")
    # "-m nbconvert" (not "-m jupyter nbconvert") works even when the jupyter scripts are not on PATH.
    nbconvert = [sys.executable, "-m", "nbconvert"]
    subprocess.run(nbconvert + ["--to", "notebook", "--execute", "--inplace", "--ExecutePreprocessor.timeout=3600",
                                "--ExecutePreprocessor.kernel_name=python3", "drug_shortage_analysis.ipynb"], check=True)
    subprocess.run(nbconvert + ["--to", "html", "drug_shortage_analysis.ipynb"], check=True)
    print("saved drug_shortage_analysis.ipynb (with outputs) and drug_shortage_analysis.html")
