# Analyst API

Base address for local testing is [localhost port 8000](http://127.0.0.1:8000/docs). Both question routes accept JSON containing one nonempty string of up to 500 characters. Additional fields, wrong types and blank questions return HTTP 422. Question responses are stateless.

## Competition contract

```powershell
$body = @{question='What was total GMV?'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/ask -ContentType application/json -Body $body
```

`POST /api/ask` always uses these three response fields for validated requests.

| Field | Type | Meaning |
|---|---|---|
| `answer` | string | Plain-language result, question back, refusal or safe error |
| `value` | number, string or null | Scalar result, winner label or null for multi-row or unavailable results |
| `sql` | string or null | Actual wrapped query on success, otherwise null |

The example produces 440228493 INR. Percentages use percentage units. “Show sales” requests clarification and “Delete all orders” is refused. Neither executes SQL. A comparison reports the absolute change as the headline and includes percentage change in the narrative when defined. The answer identifies the selected dates. Ask a new complete question to clarify.

## Dashboard and readiness

`POST /api/visualize` takes the same request. It can include interpreted text, a plan, returned rows, chart specifications, metric notes and separate supporting SQL and rows. The frontend renders charts and CSV locally. Single-value supporting trends can require a second distinct aggregation. Do not send automated competition tests to this richer route.

`GET /health` returns HTTP 200 with `{"status":"ready"}` when six required database relations are readable and nonempty. A query failure returns HTTP 503 with `{"status":"unavailable"}`. It does not test Gemini availability or every study file.

## Configuration and limits

`LLM_PROVIDER` selects `gemini`, `ollama` or `off`. `GEMINI_API_KEY` takes precedence over `LLM_API_KEY`. `LLM_MODEL` overrides the provider default. Gemini uses the Google endpoint and defaults to `gemini-3.1-flash-lite`. `LLM_BASE_URL` is restricted to Google's configured endpoint for Gemini. Ollama uses `OLLAMA_URL` and `OLLAMA_MODEL` when generic overrides are blank. `ANALYST_LLM=off` disables provider requests. Keep prompts free of personal information.

The database is read-only with no external files, a 12-second interrupt timer, a 20-row result cap and bounded memory. The planner checks allowed metrics and filters, the compiler owns SQL expressions and SQLGlot validates sources and syntax. Open-ended language can still be misinterpreted. Inspect the SQL and stated scope. No authentication is provided in the localhost demo.
