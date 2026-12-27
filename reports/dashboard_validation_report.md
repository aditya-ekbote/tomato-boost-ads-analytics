# Dashboard validation · Day 13

## Results

The final run passed 31 application test methods and six separate Chrome cases. The application suite discovered 37 methods and skipped the six opt-in Chrome tests. Those six passed separately in 49.2 seconds. The final 49-question regression passed 49/49, including both hosted planning prompts. Two earlier runs each returned a safe error on one different Gemini prompt. The exact upstream reason is unknown. One retry is now allowed for transport timeouts or selected server errors. A mock verifies the two-attempt bound. This does not guarantee model availability.

| Check | Evidence |
|---|---|
| SQL reconciliation | Day 2 query files checked against aggregate deliveries, GMV, clicks, impressions, spend, credits, attributed GMV, ROAS, city and cuisine rankings and top spender. Day 3 study and city decompositions checked against existing exports. |
| API | Live localhost GMV was ₹440,228,493.00 on both routes. POST /api/ask returned exactly answer, value and sql. The visualization route also returned chart data. |
| Browser | Installed Chrome, headless with a fresh context per case. All 12 internal destinations opened. Tested a 1536 × 1000 desktop viewport and checked main-panel horizontal overflow at 390 and 1024 pixels. |
| Interactions | Changed reporting month, checked previous-period caption, selected Kolkata and an unrelated campaign, observed the empty state, then reset. Checked definition search, ranking table, budget simulation and infeasible constraints. |
| Analyst | Write refusal, ambiguous sales prompt, top-five city CTR, latest question selection, results, executed SQL and CSV download. A separate Streamlit AppTest simulated a disconnected API. |
| Downloads | Checked nonempty CSV downloads for analyst results, budget recommendations, forecasts and alerts. |
| Restaurant | Changed browser query parameters to request RBEN001 and internal navigation. The configured demo account remained in scope. Backend tests refused missing, different and malformed restaurant IDs and reconciled two separately configured accounts. |
| Startup | Reloaded verified project workers to clear stale imports. A second launcher invocation reused all services. Health checks cover both API paths and both Streamlit ports. Dependency check passed. |

## Values and scope

| Full dataset metric | Verified value |
|---|---:|
| Delivered GMV | ₹440,228,493.00 |
| Deliveries | 766,975 |
| Active advertisers | 411 |
| Spend | ₹7,774,394.02 |
| Served impressions | 35,090,638 |
| Recorded clicks | 804,876 |
| CTR | 2.2937% |
| Attributed deliveries | 42,176 |
| Attributed deliveries per click | 5.2401% |
| Attributed GMV | ₹24,289,200.00 |
| Attributed ROAS | 3.1243× |

The study estimate is 0.528× with a 95% interval from −0.332× to 1.389×. Only the fixed early-city comparison supports this calculation. The matched sales proxy is 2.994×. The estimate cannot prove lift. Week 21 national GMV rose ₹114,736 while Kolkata fell ₹396,176. Android 7.4.0 UPI recorded 606 failures among 940 attempts. Payment logs would be needed to establish technical cause.

## Performance and corrections

Four direct calls per role without Streamlit caching gave median load times of 355 ms for 211,186 internal rows and 84 ms for 295 restaurant rows. Earlier single readings were 327 ms and 219 ms respectively. These short local samples are descriptive. Ten in-memory Kolkata filter and snapshot calls averaged 27 ms. The new restaurant predicate applies before attribution ranking and again to the output. The data cache is keyed by server role, resolved restaurant and database modification time with a ten-minute lifetime. The forecast panel, allocation data and replay are revision-keyed. Study CSVs use their own modification times. Recreate study exports after a database rebuild.

Internal tools now load only on demand. Reporting tables paginate after 50 rows. Merchant spend per attributed order is defined only for positive credited deliveries. Percentage comparisons require a complete preceding calendar window of equal length and a positive metric baseline. Click-credit follow-up on the last day is incomplete.

Chrome exposed a sidebar selector that hid labels, a previous-question label persisting above the current result, and CSV downloads triggering reruns. Navigation now targets the radio indicator only, history selection resets per answer, and download clicks preserve the page. Test selectors were also updated for the grouped sidebar and editable values.

## Local reproduction

Start from the project root with the project virtual environment and Google Chrome installed. The first test command enables two generic Gemini calls. Omit TEST_LLM for offline coverage. Browser tests use only localhost and save screenshots to [docs/screenshots](../docs/screenshots/).

```powershell
& '.\Start Tomato Boost.bat' --no-browser
$env:TEST_LLM='1'
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests
$env:TOMATO_BROWSER_TEST='1'
.\.venv\Scripts\python.exe -X utf8 -m unittest -v tests.test_end_to_end.Browser
```

## Boundaries

The restaurant process has one fixed server identity. This local demonstration has no login or network authorization. Anyone with direct access to the internal port can reach the internal app or API. Keep those ports private. The tests do not certify other browsers, physical devices or multi-tenant security. The simulated budget gains and historical prediction intervals remain subject to the limitations in the separate study reports. No files were published or deployed.

