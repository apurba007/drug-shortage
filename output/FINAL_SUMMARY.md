# Predicting U.S. Generic Drug Shortages: final results
MSDS 696 Practicum II, Apurba Poudel. Written by `src/final.py` from the result files.

## The recommendation
To the Director of Pharmacy: approve 60 days of safety stock for 50 generic injectables (the 12 controlled injectables first) by January 15, 2027. If that costs more than about one shortage a year, approve only the 12 controlled injectables.

## The one number
Of the 1,348 generic drugs on the market at the end of 2021, 22 newly ran short in 2022-2026. A 50-drug list built from injectables, controlled ones first, would have covered **4.5** of them (95% range 1.6 to 9.4). The fewest-makers list covered 0 and 50 random drugs covered 0.782.

## The caveat
That is about 0.9 shortage a year, and it misses about 80% of them. In the back-test the other 38 drugs were picked at random; filling them with the most-used injectables is untested. The shortage feed is a snapshot, so some resolved shortages are missing from the label.

## Week 3 findings (2021 table)
| comparison | short A | n A | rate A | short B | n B | rate B | rr | rr_lo | rr_hi | fisher_p |
|---|---|---|---|---|---|---|---|---|---|---|
| Finding 1: injectables vs everything else | 14 | 297 | 0.047 | 8 | 1051 | 0.008 | 6.193 | 2.623 | 14.621 | <0.001 |
|   same, against oral tablets/capsules only | 14 | 297 | 0.047 | 6 | 718 | 0.008 | 5.641 | 2.189 | 14.539 | <0.001 |
| Finding 2: controlled substances vs not | 7 | 116 | 0.060 | 15 | 1232 | 0.012 | 4.956 | 2.063 | 11.910 | 0.002 |
| Finding 3: 2 or fewer manufacturers vs 3 or more | 5 | 380 | 0.013 | 17 | 968 | 0.018 | 0.749 | 0.278 | 2.016 | 0.642 |
|   stricter cut: 1 manufacturer vs 2 or more | 0 | 166 | 0.000 | 22 | 1182 | 0.019 | 0.000 |  |  | 0.098 |
| Dead finding: no NADAC price vs priced | 12 | 433 | 0.028 | 10 | 915 | 0.011 | 2.536 | 1.104 | 5.824 | 0.036 |
| Didn't make the cut: lost a manufacturer in last 2 years | 8 | 384 | 0.021 | 14 | 964 | 0.015 | 1.435 | 0.607 | 3.392 | 0.475 |
| Didn't make the cut: recall in last 2 years | 7 | 341 | 0.021 | 15 | 1007 | 0.015 | 1.378 | 0.567 | 3.352 | 0.464 |
| Didn't make the cut: cheapest price quartile vs rest (priced drugs) | 3 | 229 | 0.013 | 7 | 686 | 0.010 | 1.284 | 0.335 | 4.924 | 0.718 |
|   within <=2 manufacturers | 4 | 96 | 0.042 | 1 | 284 | 0.004 | 11.833 | 1.339 | 104.587 | 0.016 |
|   within >=3 manufacturers | 10 | 201 | 0.050 | 7 | 767 | 0.009 | 5.451 | 2.101 | 14.143 | <0.001 |
|   controlled vs not, non-injectables only | 4 | 104 | 0.038 | 4 | 947 | 0.004 | 9.106 | 2.311 | 35.872 | 0.005 |
|   <=2 vs >=3 manufacturers, injectables only | 4 | 96 | 0.042 | 10 | 201 | 0.050 | 0.837 | 0.270 | 2.602 | 1.000 |
|   unpriced vs priced, injectables only | 12 | 261 | 0.046 | 2 | 36 | 0.056 | 0.828 | 0.193 | 3.549 | 0.681 |

## Method comparison (PR-AUC on the 2021 holdout)
Week 4 run:

| model | pr_auc | ci_lo | ci_hi | top50_hits |
|---|---|---|---|---|
| Overall rate (no ranking) | 0.016 | 0.010 | 0.023 | 0.800 |
| Fewest manufacturers first (today's rule) | 0.014 | 0.009 | 0.022 | 0.000 |
| Form lookup table (train rate by form) | 0.034 | 0.018 | 0.056 | 1.088 |
| Firth logistic regression (method) | 0.090 | 0.035 | 0.223 | 6.000 |
| Gradient boosting (alternative) | 0.066 | 0.025 | 0.187 | 2.000 |
| Injectables first, then controlled (rule) | 0.069 | 0.033 | 0.263 | 4.418 |

After the Week 5 fix (later shortages kept as training negatives):

| model | pr_auc | ci_lo | ci_hi | top50_hits |
|---|---|---|---|---|
| Overall rate (no ranking) | 0.016 | 0.010 | 0.023 | 0.800 |
| Fewest manufacturers first (today's rule) | 0.014 | 0.009 | 0.022 | 0.000 |
| Form lookup table (train rate by form) | 0.034 | 0.018 | 0.056 | 1.088 |
| Firth logistic regression (method) | 0.086 | 0.034 | 0.212 | 6.000 |
| Gradient boosting (alternative) | 0.062 | 0.024 | 0.180 | 1.000 |
| Injectables first, then controlled (rule) | 0.069 | 0.033 | 0.263 | 4.418 |

## Top-50 hits, whole period and by period
| approach | hits | lo | hi |
|---|---|---|---|
| Random 50 drugs | 0.8 | 0.2 | 5.2 |
| Fewest manufacturers first (today) | 0.0 | 0.0 | 3.6 |
| Injectables first, then controlled | 4.5 | 1.6 | 9.4 |
| Watchlist model (3 clues) | 4.4 | 1.6 | 9.4 |

| period | approach | shortages | hits | lo | hi |
|---|---|---|---|---|---|
| 2022-2023 | Fewest makers first | 18 | 0.0 | 0.0 | 3.6 |
| 2022-2023 | 50 picked at random | 18 | 0.7 | 0.2 | 5.2 |
| 2022-2023 | Injectables first, controlled on top | 18 | 3.3 | 1.0 | 8.1 |
| 2024-2026 | Fewest makers first | 4 | 0.0 | 0.0 | 3.6 |
| 2024-2026 | 50 picked at random | 4 | 0.2 | 0.0 | 3.6 |
| 2024-2026 | Injectables first, controlled on top | 4 | 1.3 | 0.2 | 5.2 |

## Supplier check (Drugs@FDA application holders)
315 generic injectables are on the market and not short; 87 have 2 or fewer makers and 29 have one. Top companies behind the thin ones:

| company | injectables | thin_injectables | controlled_injectables |
|---|---|---|---|
| FRESENIUS KABI USA | 128 | 13 | 3 |
| HIKMA | 90 | 10 | 5 |
| HOSPIRA | 57 | 10 | 4 |
| GLAND | 99 | 6 | 3 |
| AM REGENT | 25 | 6 | 1 |

The 12 controlled injectables:

| drug | n_makers | hikma | discontinuation_notice |
|---|---|---|---|
| Testosterone | 1 | 0 | 0 |
| Pentobarbital | 2 | 1 | 0 |
| Methohexital | 2 | 0 | 0 |
| Butorphanol | 2 | 1 | 0 |
| Testosterone Enanthate | 3 | 1 | 0 |
| Methadone | 4 | 1 | 0 |
| Brivaracetam | 4 | 0 | 0 |
| Ketamine | 7 | 1 | 1 |
| Buprenorphine | 7 | 1 | 0 |
| Diazepam | 8 | 1 | 0 |
| Testosterone Cypionate | 11 | 1 | 0 |
| Lacosamide | 13 | 0 | 0 |

## Today's watchlist (first 15 of 50)
| drug | rank | risk | n_mfr | injectable | controlled | discontinuation_notice |
|---|---|---|---|---|---|---|
| LACOSAMIDE | injectable | 1 | 0.127 | 13 | True | 1 | 0 |
| DIAZEPAM | injectable | 2 | 0.118 | 11 | True | 1 | 0 |
| TESTOSTERONE CYPIONATE | injectable | 3 | 0.118 | 11 | True | 1 | 0 |
| BUPRENORPHINE | injectable | 4 | 0.098 | 7 | True | 1 | 0 |
| KETAMINE | injectable | 5 | 0.098 | 7 | True | 1 | 1 |
| VANCOMYCIN | injectable | 6 | 0.090 | 34 | True | 0 | 1 |
| SODIUM CHLORIDE | injectable | 7 | 0.082 | 28 | True | 0 | 1 |
| FLUDEOXYGLUCOSE F-18 | injectable | 8 | 0.081 | 27 | True | 0 | 0 |
| BRIVARACETAM | injectable | 9 | 0.079 | 4 | True | 1 | 0 |
| METHADONE | injectable | 10 | 0.079 | 4 | True | 1 | 0 |
| DAPTOMYCIN | injectable | 11 | 0.078 | 25 | True | 0 | 1 |
| GLYCOPYRROLATE | injectable | 12 | 0.076 | 24 | True | 0 | 1 |
| PHENYLEPHRINE | injectable | 13 | 0.076 | 24 | True | 0 | 0 |
| NALOXONE | injectable | 14 | 0.075 | 23 | True | 0 | 0 |
| DOCETAXEL | injectable | 15 | 0.074 | 22 | True | 0 | 1 |

## Charts
* `wk3_chart_injectables.png`: Week 3: shortage rate, injectables vs everything else
* `wk5_chart_top50.png`: Week 5: shortages a 50-drug list would have covered (main slide)
* `final_A1_two_periods.png`: Appendix A1: same test, two periods
* `final_A2_controlled_makers.png`: Appendix A2: who makes the 12 controlled injectables

## Every output file
* `FINAL_SUMMARY.md`
* `final_A1_two_periods.csv`
* `final_A1_two_periods.png`
* `final_A2_controlled_makers.csv`
* `final_A2_controlled_makers.png`
* `final_numbers.csv`
* `run_log.txt`
* `wk3_chart_injectables.png`
* `wk3_findings.csv`
* `wk4_results.csv`
* `wk4_top50_holdout.csv`
* `wk5_chart_top50.png`
* `wk5_method_fixed.csv`
* `wk5_top50_hits.csv`
* `wk5_top50_holdout_fixed.csv`
* `wk5_watchlist_today.csv`
* `wk7_companies.csv`
* `wk7_controlled_makers.csv`
* `wk7_injectables_today.csv`
