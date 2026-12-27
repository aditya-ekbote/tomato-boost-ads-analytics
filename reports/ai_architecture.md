# Day 8 · Tomato Boost analyst

## What changed

The earlier analyst already used a read-only database, fixed business queries and a local model for unfamiliar wording. The calculations were SQL-backed. Some labels, analysis windows and the sales team's 3× claim were fixed narrative context. The claim is distinct from the calculated last-click proxy. No answer lookup table is used.

The old planner handled a single metric and narrow filters. Android GMV in Delhi was previously treated as unsupported. The regression now requires the amount computed independently from delivered orders with both filters. A previous parser mistook “for sponsored taps” for a location. In development, splitting on “and then” broke the converting-customer question. Treating a leading unknown location as filler also returned national GMV for “London GMV”. The regression suite and additional planner tests exercise these cases. Unverified terms on the local metric path now trigger clarification.

## Request flow

1. FastAPI accepts one question of 1–500 characters at `POST /api/ask`. The JSON fields are exactly `answer`, `value`, `sql`. Invalid bodies return a generic 422. Clarifications and refusals return null value and SQL. There is no conversational memory.
2. The agent refuses writes, supplied SQL and internal-access requests. Reviewed Day 2 and Day 3 queries handle fixed analyses such as launch AOV, advertiser concentration, the matched rollout comparison and the week-21 incident. Their scope cannot be freely segmented.
3. The planner resolves restaurant names and IDs, campaigns, cities, cuisines and order segments against DuckDB. It uses the observed calendar from April 6 through October 4, 2026. Study weeks start Monday. Last week means the preceding Monday–Sunday and last month means September. Answers state inclusive dates. Two-period differences run from earlier to later. Percentage metrics show percentage-point differences alongside relative changes.
4. Familiar metric names run offline. Unfamiliar measure wording such as “What did merchants pay for sponsored taps?” requires a provider. Gemini receives question text with recognized restaurant and campaign identifiers replaced, metric descriptions, allowed dimensions, filter tokens and periods. It never receives the database, result rows or a tool for executing SQL. Other user text can leave the machine. Avoid sensitive input.
5. Gemini or Ollama returns a structured intent. Pydantic checks types, bounds and allowed actions. The planner checks scope tokens, periods and identifiers. A model response cannot supply SQL, new filter values or an answer. Malformed plans, missing credentials, quota errors and timeouts lead to safe messages. Named metrics remain available.
6. The compiler uses [metrics](../semantic_layer/metrics.yml), [dimensions](../semantic_layer/dimensions.yml), [compatible relationships](../semantic_layer/relationships.yml) and [synonyms](../semantic_layer/synonyms.yml). It joins facts to one restaurant by ID. Click attribution uses the Q6 provisional last-click rule, aggregates credit per click and then applies click-date filters. One click can have several orders. The share of clicks converting counts each click once.
7. SQLGlot checks statement type, base tables, approved columns, functions and join predicates. DuckDB binds the query with EXPLAIN, opens read-only, disables external access and extension loading, uses two threads and a 768 MB memory limit per connection, disables spill and interrupts analytical queries after 12 seconds. The returned SQL includes the executed 20-row wrapper. Numeric values come from query results. A single ranked winner returns a label. Multi-row outputs generally have null headline values.

## Supported examples and boundaries

| Ask | Interpretation |
|---|---|
| GMV and AOV in Delhi and Mumbai | Separate city totals using delivered items |
| Bottom 3 cities by CTR | Total clicks divided by total served impressions per city |
| Payment failures in Kolkata Android 7.4.0 UPI week 21 | Failed attempts with all four filters and a study week |
| Monthly spend for CMP0001 | Recorded click charges at campaign-day grain |
| Compare June vs July GMV | Change in INR and relative percentage |
| How does incremental ROAS compare with sales ROAS? | Matched early-city windows with pre-trend warning |

Up to five compatible measures, two dimensions and 20 output rows are supported. Long weekly trends show only the first 20 rows. Use a shorter period for later weeks. Rank by the first measure. Comparisons between two periods require a single selection. Incompatible grains such as GMV and campaign impressions, platform CTR, unsupported dimensions and ambiguous sales or conversion requests require rephrasing. Bare orders default to delivered orders. Use order attempts for the full funnel. Negative or exclusion filters are unsupported. Free text is imperfect and unfamiliar phrasing can still be misclassified or refused. Check the stated scope and SQL. The incident analysis suggests a checkout problem and cannot determine its technical cause.

## Operations and evidence

Use the ignored root `.env` and [.env.example](../.env.example). Gemini uses `GEMINI_API_KEY` or the fallback `LLM_API_KEY` and defaults to `gemini-3.1-flash-lite`. The Google endpoint is pinned. Each request has an 18-second timeout and at most one retry for transport timeouts or selected server errors. For Ollama set `LLM_PROVIDER=ollama` and leave generic model and URL overrides blank for local defaults. Set `LLM_PROVIDER=off` for offline use. Restart FastAPI after changes. The launcher reuses running services.

The analyst is an internal, unauthenticated localhost service with full analytical scope. The restaurant demo uses a server-configured restaurant ID and has no analyst entry point. Anyone able to reach the internal API can ask cross-restaurant questions. Enforce authentication and server-side authorization before any shared access. The competition endpoint does not return charts. No deployment or publication was performed.

See the [regression report](ai_regression_report.md), [question-level results](../tests/ai_regression_questions.csv) and [extra planner tests](../tests/test_planner.py). The 49 cases include 15 fresh SQL comparisons and two live Gemini prompts. They do not measure hidden-question accuracy. The Ollama adapter was exercised with a mock. Live provider outages and quota exhaustion were not induced.

Run from the project root in PowerShell.

```powershell
$env:TEST_LLM='1'
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```



## Day 9 chart extension

The internal Streamlit client calls `POST /api/visualize`. Each request creates an isolated context for the normalized question, plan, executed rows, result and metric notes. Plotly renders deterministic chart specifications based on grain, grouping and units. A time series uses a line, a sorted multi-row list uses horizontal bars, category comparisons use bars, composition uses a ring, and an aggregate uses a KPI. Scalar order or campaign metrics can add an independent date breakdown. The fixed incident analysis adds a daily query. Supporting queries are shown separately. The rollout uses saved Day 3 uncertainty only when the point estimate matches. No model-generated data or SQL is executed. History keeps up to 15 independent results in Streamlit session memory. [Independent accuracy](ai_test_report.md).
