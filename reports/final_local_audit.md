# Tomato Boost · Local submission audit

**Decision: ready for a local walkthrough. Public submission is incomplete.** Evidence below covers implementation and verification. Only the competition can award points. This audit does not assign a projected score.

## Mandatory requirements

| Requirement | Evidence | Verification | Status | Remaining limitation and correction |
|---|---|---|---|---|
| M1 · Tested models and definitions | [Model](../docs/data_model.md), [dictionary](../database/data_dictionary.md), [metric choices](../docs/metric_decisions.md) | Rebuilt all seven inputs. Checked uniqueness, required fields, relationships, snapshot counts, spend and attribution. | Local pass | Eight review categories remain visible. Confirm early delivery, billing adjustments and attribution rules with owners. |
| M2 · Fifteen answers with SQL | [Answer table](../analysis/business_questions_results.md), [queries](../sql/questions/), [checks](../database/tests/business.py) | Executed all 15 and compared all answer cells against independent calculations. | Local pass | External answer key unavailable. Preserve the alternative denominator and date interpretations. |
| M3 · Incrementality | [Study](causal_inference_report.md), [notebook](../analysis/incrementality.ipynb) | Recomputed early versus late changes, matched spend, intervals, event study, placebo and trend sensitivity. | Local pass | Nine nonrandom cities, different pre-trends and zero-crossing intervals. Run randomized holdouts. |
| M4 · Incident analysis | [Investigation](root_cause_report.md), [decomposition](../analysis/results/week21_results.csv) | Checked all nine cities, exact component sums, segment counts, contemporaneous peers and recovery. | Local pass | Concentration on Android 7.4.0 UPI is established. Release and gateway logs are needed to prove root cause and estimate unique missed purchases. |
| M5 · Two dashboards | [Screenshots](../docs/screenshots/), [browser suite](../tests/test_end_to_end.py) | Rendered all pages in Chrome, simulated URL manipulation, tested filtering and downloads. | Local pass | The local demo allows switching between simulated accounts. Fixed mode remains available. Add identity verification and restricted data access before multi-tenant use. Hosting remains outstanding. |
| M6 · Semantic AI analyst | [YAML](../semantic_layer/), [API](../docs/api.md), [judge set](../tests/ai_benchmark_20.csv), [first pass](ai_test_report_initial.md) | Exact contract, real SQL, chart selection, refusal, clarification and hosted prompts checked. 19/20 initial judge set, 20/20 after fixes. | Local implementation verified, deployment pending | Hidden prompts and public endpoint untested. Add access controls, rate limits, provider quotas and remote smoke checks. |
| M7 · Two-page leadership readout | [PDF](executive_readout.pdf), [source](executive_readout_source/build.py), [renders](executive_readout_preview/) | Verified two A4 pages, extracted text, reviewed both renders and reconciled cited values. | Local pass | Public PDF link still required. Approve and publish only the final artifact on Day 15. |

## Bonus

| Requirement | Evidence and verification | Status | Remaining limitation and correction |
|---|---|---|---|
| Budget optimiser | [Simulator study](budget_optimization_report.md). Checked all four objectives, three risk profiles, integer-paise constraints, stability and invalid inputs. | Local pass | Marginal yields are assumptions. Test a small randomized allocation against unchanged controls. |
| Forecast with uncertainty | [Forecast study](forecasting_report.md). Checked chronological windows, all seven metrics, daily interval ordering, bounds, horizons and reproducibility. | Local pass | National GMV 95% coverage was about 90–92%. Recalibrate with more history and track shifts. |
| Automated alerts | [Replay](anomaly_detection_report.md). Detected the payment spike on day zero and GMV decline on day one without a hardcoded incident. Tested stable data, small groups, zero denominators and duplicate handling. | Local pass | 1,408 of 1,501 alert-days are budget breaches. Separate policy alerts and label additional incidents before estimating precision. |

## Local deliverables checklist

- [x] [Executive readout](executive_readout.pdf), [editable source](executive_readout_source/README.md), [page 1](executive_readout_preview/page-1.png) and [page 2](executive_readout_preview/page-2.png)
- [x] [README](../README.md), [architecture](../docs/architecture.md), [setup](../docs/setup.md), [API](../docs/api.md), [methods](../docs/methodology.md), [metric decisions](../docs/metric_decisions.md) and [troubleshooting](../docs/troubleshooting.md)
- [x] [Walkthrough](../docs/walkthrough_preparation.md), [two-minute introduction and five-minute demo](../docs/demo_script.md), [20 technical and 10 business questions](../docs/interview_questions.md)
- [x] [Final tests](final_test_results.md), [independent replay](ai_day14_results.csv), [genuine errors](ai_error_analysis_initial.md) and [corrections](ai_error_analysis.md)
- [x] [Dockerfile](../Dockerfile), [local template](../compose.example.yml), [startup](../scripts/serve.py), [API health](../backend/main.py), [example settings](../.env.example), [Git exclusions](../.gitignore), [image exclusions](../.dockerignore) and [deployment plan](../docs/deployment_plan.md)
- [ ] Docker build and container startup validation on a Docker-equipped host
- [ ] Eligible public repository created after the competition unlock
- [ ] Approved live dashboards and POST /api/ask endpoint with judge access
- [ ] Public PDF URL and final external submission

## Issues corrected during the audit

The plotting, statistical and PDF dependencies were absent from the original environment manifest. They are now specified separately for development. The application can resolve a mounted snapshot via an environment variable and reports sanitized readiness errors. The repository exclusions cover source data, local secrets, database files and the raw-sample quality report. The build context excludes private inputs. Before any publication, inspect all derived files for permitted disclosure. This is especially important for merchant names, notebooks, screenshots and row-level recommendations.

## Day 15 handoff

See the [security audit](security_audit.md) for the final local checks and limitations. The [submission report](submission_report.pdf) includes the two-page readout and the 15 answers.

Use one HTTPS gateway, isolated API and Streamlit services, read-only snapshot releases and static PDF hosting. Decide data rights, eligible account and unlock timing, hosting budget and region, domains, demo identity, evaluator authorization and model quota. Verify cold starts, authentication, secret handling and external contract access before submitting links. No repository creation, deployment or publication was performed.
