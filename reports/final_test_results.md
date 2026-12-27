# Final local test record

## Scope and outcome

All **40 unittest methods passed** in one run with both optional flags enabled. The run took 66.017 seconds, with no skips. Six methods used installed Chrome against the local services. The 49 regression prompts are inside the API suite and must not be added to the method count. TestClient, live HTTP and browser tests have different roles.

| Check | Observed result |
|---|---|
| Rebuild from source | Seven raw CSVs, 1,656,881 rows, temporary file built and compared with the existing DuckDB. No replacement of the original. |
| Model audit | 117 checks, eight review categories and zero failures. |
| SQL | 15 files executed by the answer generator. All 15 independently verified at the result-cell level by [business.py](../database/tests/business.py). |
| Study scripts | Both primary analyses and the bonus runner exited successfully. Assertions include early exposure checks and exact GMV reconciliation. |
| Notebook replay | All five plain-Python notebook cell sequences executed separately, preserving their source files. |
| Original API regression | [49/49](ai_regression_report.md), including two generic Gemini cases. Invalid requests, database failures and safety tests are separate. |
| Independent evaluation | Initial [58/60](ai_test_report_initial.md), including 19/20 benchmark and 20/20 holdout. [Day 14 replay](ai_day14_results.csv) passed 60/60, including 41/41 chart types and 5/5 hosted-route prompts. Mean end-to-end test time was 0.224 seconds, excluding separate verification. |
| Live HTTP | GET /health returned ready. The GMV headline was 440228493 and the response key set was exactly answer, value, sql. A delete request was refused. “Show sales” prompted clarification. Top three cities produced a ranking chart with three rows. |
| Browser | Navigation, filters, prior-period comparison, empty selections, mobile layout, merchant URL tampering, analyst history, SQL visibility, four downloads, budget infeasibility and all three bonus pages passed. |
| Readiness | Healthy and unavailable database responses, service command selection, bad ports, missing merchant identity, private mounts and API-only key configuration passed. Python dependency check reported no broken requirements. |
| PDF | ReportLab output reopened in pypdf. Poppler reported exactly two 595.276 × 841.89 point A4 pages. Both final PNG renders were visually inspected for type, INR glyphs, charts, margins and clipping. |

## Independent reconciliation

[Verification script](../scripts/verify_readout.py) compares a fresh build with the working snapshot, then calculates rollout changes from order records, matches spend directly to clicks, sums credit through the independent ASOF bridge, and checks all nine city changes and the national total.

| Measure | Observed |
|---|---:|
| Deliveries and delivered GMV | 766,975 and ₹440,228,493.00 |
| Clicks and click charges | 804,876 and ₹7,774,394.02 |
| Served impressions and credited deliveries | 35,090,638 and 42,176 |
| Matched attributed GMV and spend | ₹4,887,827 and ₹1,632,699.22 |
| Estimated additional deliveries and GMV | 1,515 and ₹862,731.40 |
| Matched and incremental ROAS | 2.993709× and 0.528408× |
| Kolkata and national change | −₹396,176 and +₹114,736 |
| Android 7.4.0 UPI in Kolkata, August 24–29 | 606 failed attempts of 940 |

The eight model review categories cover overlapping observations. They include missing customer IDs (397 attempts, 382 deliveries), 1,408 over-budget days, 271 out-of-schedule days with 368 clicks, 25 pre-launch days with 36 clicks and 1,200 excess repeated order rows in raw data. These are not eight independent groups of lost sales.

## Reproduce

Use [setup](../docs/setup.md). For the combined run, start the launcher, set `TEST_LLM=1` and `TOMATO_BROWSER_TEST=1` and run `python -X utf8 -m unittest discover -s tests -v` in the prepared environment. All SQL and analytics ran locally. Only designated generic provider prompts used the configured Gemini API. No files were submitted to an external service.

The after-fix benchmark reused the same cases. The score cannot represent unseen judge questions. The hosted provider has exhibited intermittent failures in earlier runs. Docker was unavailable, so the template has no image-build or container-runtime sign-off. Public access, uptime, remote authentication and grading remain untested.

## Handoff checks

A local check resolved 204 relative Markdown references in the main documentation and reports and found no broken targets. The README includes all 15 question files. The interview document contains 20 technical and 10 business answers. The final PDF text includes the matched and incremental ratios, interval limits, city loss, conversion loss, failure cohort and recovery amount. Calculations from the final exports confirm 84.4% of the decline came from conversion and 85.8% of the GMV gap closed the following week.

An exact-match check against the configured local provider key found no copies in the scanned project outputs. This limited check does not establish permission to publish the export or any derived rows. Review the public file selection separately.

Executive PDF SHA-256: `9594599e1b899e3a26335c8182c310a5c974d1f02183b81832edd18069cf1d94`.
