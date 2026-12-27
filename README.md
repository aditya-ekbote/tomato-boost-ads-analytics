# Tomato Boost Ads Analytics

**Would customers have placed the same orders without Boost?** Restaurants pay for each ad click. This project tests the sales team’s claim that every ₹1 spent on Boost generates ₹3 in sales. It also investigates a sharp drop in Kolkata orders.

[Full submission report](reports/submission_report.pdf) · [Two-page executive readout](reports/executive_readout.pdf) · [Security audit](reports/security_audit.md) · [Competition audit](reports/final_local_audit.md) · [Test results](reports/final_test_results.md) · [Five-minute demo](docs/demo_script.md)

**Run locally** · [Setup guide](docs/setup.md) · [Business questions and SQL](analysis/business_questions_results.md) · [Data dictionary](database/data_dictionary.md)

The original CSV files, DuckDB database and API credentials are excluded. The reports and analytical results can be reviewed without those files. Dashboard links below point to your own machine after startup.

![Executive overview with delivered sales, ad performance and weekly trends](docs/screenshots/overview.png)

## Key findings

Return on ad spend (ROAS) compares sales with advertising costs. **Attributed sales** are purchases linked to a click. **Incremental sales** are the additional purchases customers would not have made without the ad.

| Decision | Evidence | Implication |
|---|---|---|
| How to describe returns | Attributed ROAS was **3.124×** over six months and **2.994×** in the four early cities during the study. | Explain how clicks receive credit. Some customers would have ordered anyway. |
| Whether to raise prices | Estimated incremental ROAS is **0.528×**, with a 95% interval of **−0.332× to 1.389×**. | Test pricing with a randomly selected comparison group before raising prices. |
| Where to investigate losses | Kolkata lost **₹396,176** in week 21 while India gained **₹114,736**. Android 7.4.0 UPI failed on **606 of 940** attempts. | Check gateway logs and monitor checkout by city, version and payment method. |

## Run locally

Use Python 3.11 and the authorized seven-file export. [Setup](docs/setup.md) explains data access, optional dependencies, notebooks and every service. For a new Windows environment, place the original CSVs in `data/raw/` and run these commands from the project root.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe database/build_database.py
.\.venv\Scripts\python.exe analysis/run_questions.py
& '.\Start Tomato Boost.bat'
```

On a prepared Windows machine, double-click [Start Tomato Boost.bat](Start%20Tomato%20Boost.bat). It waits for local services and opens the [local landing page](http://127.0.0.1:8000/). Choose the [ads dashboard](http://127.0.0.1:8501), [restaurant demo](http://127.0.0.1:8502) or [AI analyst](http://127.0.0.1:8501/?view=analyst). The [full report](http://127.0.0.1:8000/report.pdf) includes the CFO memo, checkout investigation and answers to all 15 questions. The [two-page brief](http://127.0.0.1:8000/executive.pdf) is also available separately. [API docs](http://127.0.0.1:8000/docs) run on port 8000. Named metrics work offline. Set `LLM_PROVIDER=off` to disable provider calls explicitly. Only the API needs a Gemini key for hosted planning. Never commit a real environment file.

### Restaurant portal

Set `TOMATO_DEMO_MODE=true` in the local `.env` and restart the restaurant process once after changing settings. The launcher reuses running services. Open [the portal](http://127.0.0.1:8502), optionally narrow by city and cuisine, then type a name, city or ID in **Restaurant**. Changing accounts keeps the reporting period. Reset restores all filters and the default account.

`TOMATO_RESTAURANT_ID=RCHE093` sets the starting restaurant. With `TOMATO_DEMO_MODE=false` or missing, only that configured account is available. Demo mode lets **every visitor** see all simulated accounts individually. Neither setting authenticates users. Real restaurant data requires sign-in and server-side account permissions, with the internal dashboard and API separately protected.


For hosted setup, see [Railway and Streamlit deployment](docs/hosted_setup.md). Keep the dataset private and enter credentials only in the hosting providers' secret settings.

## Dataset and data model

The study covers 26 weeks in India, each starting on Monday, from April 6 to October 4, 2026, across nine cities and 1,080 restaurants. Seven CSVs contain 1,656,881 rows covering order attempts, clicks, daily campaign impressions, campaigns, restaurants, sessions and calendar observations. All timestamps use IST. Prices are INR.

The database build standardizes 369 city names and resolves 1,200 repeated order IDs. The 397 attempts without customer IDs still count in totals but cannot be linked to clicks. The data includes 271 days of early activity across campaigns and 1,408 daily budget overruns. Spend uses actual click charges.

```mermaid
flowchart LR
    CSV[Private CSVs] --> R[DuckDB raw]
    R --> C[Typed clean tables]
    C --> M[Dimensional mart]
    C --> D[Daily aggregates]
    M --> T[SQL checks and research]
    D --> T
    D --> UI[Streamlit dashboards]
    C --> UI
    YAML[Semantic YAML] --> API[FastAPI planner]
    API --> Q[Validated read-only SQL]
    Q --> D
    Q --> C
    API --> A[Internal analyst and charts]
    T --> PDF[Executive readout]
```

![Dimensional model and keys](docs/data_model.svg)

[Architecture](docs/architecture.md) · [How the tables connect](docs/data_model.md) · [Dictionary](database/data_dictionary.md) · [Cleaning](database/decisions.md) · [Metric decisions](docs/metric_decisions.md)

**Stack** — Python, DuckDB, Pandas and NumPy for data and simulation, SciPy and Matplotlib for the studies, FastAPI, SQLGlot, Pydantic, YAML and optional Gemini or Ollama for questions, Streamlit and Plotly for dashboards, Playwright for browser checks and ReportLab for the PDF.

## Fifteen business questions

Gross merchandise value (GMV) counts delivered items before discounts and excludes delivery fees. Average order value (AOV) divides GMV by deliveries. Click-through rate (CTR) divides clicks by served impressions.

[Complete answer table and explanations](analysis/business_questions_results.md) · [CSV](analysis/business_questions_results.csv) · [Independent SQL checks](reports/sql_validation_report.md)

| Question and SQL | Result |
|---|---|
| [01 · Delivered GMV](sql/questions/q01_total_gmv.sql) | ₹440,228,493 on 766,975 deliveries |
| [02 · Active advertisers](sql/questions/q02_boost_restaurants.sql) | 411 restaurants |
| [03 · CTR](sql/questions/q03_overall_ctr.sql) | 804,876 clicks / 35,090,638 served impressions = 2.2937% |
| [04 · Clicks leading to a delivery](sql/questions/q04_converted_clicks.sql) | 42,150 / 804,876 = 5.2368% |
| [05 · Spend](sql/questions/q05_ad_spend.sql) | ₹7,774,394.02 in actual charges |
| [06 · Attributed ROAS](sql/questions/q06_sales_roas.sql) | ₹24,289,200 / spend = 3.1243× |
| [07 · Highest city CTR](sql/questions/q07_city_ctr.sql) | Ahmedabad, 3.3280% |
| [08 · Cuisine conversion](sql/questions/q08_cuisine_conversion.sql) | Pizza, 5.9632 attributed orders per 100 clicks |
| [09 · AOV at first ad activity](sql/questions/q09_launch_aov.sql) | ₹583.62 to ₹573.52, down 1.731% |
| [10 · Kolkata minimum](sql/questions/q10_kolkata_weekly_gmv.sql) | August 24–30, ₹1,498,844 |
| [11 · Unsuccessful attempts](sql/questions/q11_order_status.sql) | 3.9486% cancelled and 1.5888% payment failed |
| [12 · Highest spender](sql/questions/q12_top_spender.sql) | RCHE093, Chennai, ₹40,783.67 |
| [13 · Spend concentration](sql/questions/q13_top_decile_spend.sql) | Top 42 paying restaurants contributed 19.2562% |
| [14 · India week 21](sql/questions/q14_india_weekly_gmv.sql) | Up 0.6652% from week 20 |
| [15 · Distinct converting customers](sql/questions/q15_distinct_customers.sql) | 34,483 |

## Measuring impact and investigating the incident

[Incrementality](reports/causal_inference_report.md) compares changes in all restaurants across four early and five later cities. We compared seven weeks before launch with seven weeks after it, skipping weeks when ads ran ahead of schedule. The estimated gain was 1,515 deliveries and ₹862,731 in GMV. Both confidence intervals include zero. The groups showed a similar sales gap even before launch, so we cannot tell how much of the gain Boost caused.

[Week 21](reports/root_cause_report.md) examines visits, deliveries per visit and average order value. Fewer deliveries per visit account for ₹334,263 of Kolkata’s decline. Payment failures rose from 53 to 648 and fell to 56 the next week. Payment logs are needed to confirm what went wrong.

[Methods](docs/methodology.md) · [Incrementality dashboard](docs/screenshots/incrementality.png) · [Incident dashboard](docs/screenshots/incident.png) · [Restaurant view](docs/screenshots/restaurant.png)

## Ask the analyst

The analyst handles familiar questions locally. For unfamiliar wording, a language model can suggest which metrics and filters to use. The backend checks that plan, builds a read-only SQL query and calculates the answer in DuckDB. It asks for clarification when needed and refuses requests to change data.

```http
POST /api/ask
Content-Type: application/json

{"question":"What was total GMV?"}
```

The exact response has `answer`, `value` and `sql`. For this question, the numeric result is 440228493. The internal dashboard uses `POST /api/visualize` for supporting data, SQL and Plotly charts. [API guide](docs/api.md) · [Analyst design](reports/ai_architecture.md) · [Screenshot](docs/screenshots/analyst.png)

**Independent first pass** — 58/60 overall, [19/20 benchmark](tests/ai_benchmark_20.csv) and [20/20 holdout](tests/ai_holdout_questions.csv). Two false clarifications were corrected. The rerun passed all 60 questions using the same prompts. The [first-pass evaluation](reports/ai_test_report_initial.md) and [error walkthrough](reports/ai_error_analysis.md) distinguish these from the [original regression](reports/ai_regression_report.md). These tests do not predict hidden-question accuracy.

## Planning and monitoring

| Tool | How to use it | Main caution |
|---|---|---|
| [Budget Optimiser](reports/budget_optimization_report.md) | Set eligible campaigns, budget, objective and risk, then run the [simulator](docs/screenshots/budget.png). | Test budget changes before committing funds. |
| [Forecasting](reports/forecasting_report.md) | Choose a city, metric and 7, 14 or 28 days. Review [bands and errors](docs/screenshots/forecast.png). | The simulated forecast starts October 5, 2026. Past outcomes fell outside the predicted ranges more often than expected. |
| [Anomaly Monitor](reports/anomaly_detection_report.md) | Filter [replay](docs/screenshots/alerts.png) to Kolkata, August 24–30 and failure or GMV. | Same-day payment detection and next-day GMV detection do not establish causation. |

## Tests and project files

```powershell
.\.venv\Scripts\python.exe scripts/audit_repository.py
.\.venv\Scripts\python.exe database/model_checks.py
.\.venv\Scripts\python.exe database/tests/business.py
.\.venv\Scripts\python.exe -m scripts.verify_readout
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

See [setup](docs/setup.md) for live model, independent evaluation and browser flags. [Final test record](reports/final_test_results.md) · [Troubleshooting](docs/troubleshooting.md)

| Directory | Contents |
|---|---|
| `data/raw`, `datasets` | Private inputs and original specifications |
| `database`, `sql` | Build, dimensional models, tests and 15 queries |
| `analysis` | Reproducible scripts, notebooks and results |
| `backend`, `semantic_layer` | Metrics, planner, query safety and analytical services |
| `frontend` | Dashboard pages and shared components |
| `tests`, `scripts` | Reference SQL, regression, verification and service startup |
| `reports`, `docs` | Studies, executive brief, screenshots, audit and walkthrough |

## Remaining work

Confirm the sales team’s attribution rule, review billing exceptions and obtain payment logs. Test capped prices and measure whether extra sales cover costs. Add restaurant sign-in, usage limits and more forecast history. The [deployment plan](docs/deployment_plan.md) covers the remaining access, data-rights and hosting decisions. Public hosting is pending.
