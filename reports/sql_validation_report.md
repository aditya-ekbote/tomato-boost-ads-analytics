# Day 6 | Modelling and SQL audit

**All 15 saved queries matched the independent calculations.** Both regenerated answer files have the same SHA-256 digests as before the audit. The [CSV](../analysis/business_questions_results.csv) and [Markdown table](../analysis/business_questions_results.md) preserve the existing definitions.

## M1 · Model and quality

The seven original CSVs and raw copies matched byte for byte. The existing importer preserved raw text, resolved repeated order IDs, validated types and keys, and aggregated click charges before combining them with impressions. Its daily totals reconciled nationally. It lacked a countrywide date dimension, a reusable order-credit mapping and checks for offsetting errors in individual days.

The [new mart](../docs/data_model.md) adds five dimensions, five facts and a credit bridge. The install transaction changed only views. A separate temporary rebuild from 1,656,881 raw rows verified the full build path. The [quality report](../database/data_quality_summary.md) includes import diagnostics and model checks. [Lineage](../docs/data_lineage.md) identifies the existing dashboard and API paths.

The standalone suite returned **109 passes, eight review flags and zero failures**. Snapshot counts in [snapshot.json](../database/tests/snapshot.json) are specific to this export. Review these baselines before accepting a new export. The suite also tests required values, keys, ownership, dates, statuses, amounts, impression bounds, city-day totals, campaign-day totals, and exact credit assignments. Key constraints are tested at validation time. The database does not enforce them on arbitrary later writes.

The eight overlapping flags cover 1,200 excess raw order copies, 397 cleaned attempts with missing customer IDs (382 delivered), 1,408 campaign-days above budget, 271 out-of-schedule days with 368 clicks, and 25 pre-rollout days with 36 clicks. All original records remain available. Recorded charges remain uncapped.

## M2 · Results and independent checks

[Independent verifier](../database/tests/business.py) compares every column and row, including ranking order. Float tolerance is 1e-11 relative or 1e-9 absolute. Both implementations share the cleaned export. Agreement validates the calculations under the chosen definitions. The competition answer key was unavailable.

| Q | Primary result | Independent check |
|---|---|---|
| 1 | ₹440,228,493 | Sum 766,975 deliveries across city-days |
| 2 | 411 advertisers | Union of owners with positive impressions or clicks |
| 3 | 2.2937% | 804,876 clicks / 35,090,638 served, using daily totals |
| 4 | 5.2368% | 42,150 distinct converting clicks / all clicks |
| 5 | ₹7,774,394.02 | Sum original click charges as decimal |
| 6 | 3.1243× | ₹24,289,200 credited by ASOF matching / recorded spend |
| 7 | Ahmedabad, 3.3280% | Separate impression and click aggregates across nine cities |
| 8 | Pizza, 5.9632% | Campaign-day credits by cuisine. Compared all eight groups |
| 9 | ₹583.62 to ₹573.52, down ₹10.10 | First positive impression and scheduled date, separately pooled |
| 10 | Kolkata down ₹396,176 to ₹1,498,844 | All 26 weeks from individual delivered values, previous week looked up independently |
| 11 | 3.9486% cancelled and 1.5888% payment failures | Distinct raw IDs by status / 811,935 attempts |
| 12 | RCHE093, ₹40,783.67 | Restaurant ranking from daily spend |
| 13 | 19.2562% | First 42 of 411 spenders in a separate sorted list, rounding up |
| 14 | +₹114,736 (+0.6652%) | Sum all nine cities from order dates using both week conventions |
| 15 | 34,483 customers | Distinct order customers in the independent credit bridge |

## Interpretation checks

| Choice | Alternative calculation | Why the primary result stands |
|---|---|---|
| Delivered gross item value | All attempts total ₹466,038,637. Delivered items less discounts total ₹425,555,587. Adding fees to that gives ₹438,146,397. | Failed and cancelled attempts did not deliver goods. Discount funding and platform revenue are unknown. |
| Served impressions | 22,838,649 viewable impressions imply 3.5242% | Individual clicks cannot be linked to viewable exposures. |
| 24-hour last click | 1 hour gives 1,749 orders and 0.1293×. 24 hours gives 42,176 and 3.1243×. Seven days gives 51,078 and 3.7868×. | Provisional policy. Final-day clicks lack full follow-up. A prior chat summary misstated the seven-day ratio. The original answer file was correct. |
| First observed ad | Scheduled launch gives ₹583.56 to ₹573.48, down ₹10.08. Dates differ for 229 advertisers. | First observed exposure captures early activity. Neither comparison establishes cause. |
| Study week 21 | Aug 24–30 grew 0.6652% nationally. ISO May 18–24 fell 0.7118% (₹118,154). | The August week coincides with Kolkata’s minimum. Both are shown in Q14. |

Sales has not provided its exact attribution window or revenue basis. The 3.1243× proxy cannot establish incremental return. The [rollout analysis](../analysis/results/analysis_summary.md) reports an uncertain estimate with a confidence interval spanning zero.

## Local verification

All ten application test methods passed, including dashboard filter changes, restaurant restrictions, missing data, error handling, SQL safety and the [49-question API suite](ai_test_report.md) with two live local Ollama calls. FastAPI emitted a TestClient dependency deprecation warning. Streamlit emitted test-context warnings. Neither failed a test. This run covered local application behavior and did not evaluate hidden questions.

Run from the project root in PowerShell. The first command is only needed for an older database without the views. Future database builds install them automatically.

```powershell
.\.venv\Scripts\python.exe database/model_checks.py --install
.\.venv\Scripts\python.exe database/model_checks.py
.\.venv\Scripts\python.exe database/tests/business.py
.\.venv\Scripts\python.exe analysis/run_questions.py
$env:TEST_OLLAMA = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
