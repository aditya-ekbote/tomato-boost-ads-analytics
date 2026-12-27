# Proposed hosting plan · no deployment performed

The local system is ready for evaluation. Publication, external accounts and infrastructure changes are reserved for Day 15.

## Recommended design

Use one HTTPS gateway with WebSocket support and three separate processes built from one application image.

| Route | Destination | Access before publication |
|---|---|---|
| `/api/ask` | FastAPI on 8000 | Preserve the exact evaluator contract. Agree on judge access and rate limits. |
| `/api/visualize` | Same FastAPI, internal network | Use server-to-server access for the analyst UI. |
| `/health` | API readiness | Return status only. Monitor UI health separately at `/_stcore/health`. |
| Internal dashboard host | Streamlit on 8501 | Use protected evaluator access or an approved sanitized dataset. |
| Restaurant demo host | Separate Streamlit on 8502 | Use an approved simulated snapshot for switching. Otherwise keep the fixed account. Production needs verified tenant claims. |
| `/`, `/executive.pdf`, `/report.pdf` | FastAPI | Review both PDFs and configure dashboard base URLs before publication. |

Separate dashboard hostnames preserve Streamlit's root paths. The local landing page uses TOMATO_INTERNAL_URL and TOMATO_RESTAURANT_URL. Replace loopback defaults with approved HTTPS destinations for the hosted version. Keep credentials exclusively in the API service's secret manager. Separate test and production quotas. Use request limits, timeouts and monitoring without recording raw prompts, SQL results or secrets. The local app does not implement these gateway controls or multi-tenant authentication.

## Files and startup

- [Dockerfile](../Dockerfile) uses Python 3.11 and a non-root account. [Build exclusions](../.dockerignore) exclude private CSVs, environment files, secrets and database binaries. Review the included study exports for permission before any image leaves the machine.
- [Service entry point](../scripts/serve.py) chooses `TOMATO_SERVICE=api`, `internal` or `restaurant`. It respects `PORT` and `TOMATO_HOST` and requires an explicit restaurant ID for the restaurant container.
- [Compose template](../compose.example.yml) binds only localhost and mounts an existing `TOMATO_SNAPSHOT` read-only. It defaults to offline planning. The internal app uses `TOMATO_API_URL`. This local template shares the file across services. For untrusted hosting, provide a separately restricted merchant database and remove internal study exports from that image.
- `TOMATO_DB_PATH` must point to a readable local DuckDB file. The Windows development path defaults to `database/tomato.duckdb`. The container defaults to `/data/tomato.duckdb`. Do not rely on a Windows drive or a persistent writable application directory.

## Snapshot lifecycle

1. Build in a trusted job using approved source data. Run key, relationship, attribution, SQL and study checks against the same release. Record a checksum, schema version and release date.
2. Store the validated database privately. Prefer a read-only volume. For ephemeral hosts use a separate startup job to copy a verified snapshot into a local volume, then mount it read-only in the service. Reserve space for the whole file and a staged replacement. No remote fetcher or credentials are embedded here.
3. Start only after verification. Keep the previous snapshot and image for rollback. Replace whole releases and restart workers to clear cached dimensions, study CSVs and data. Avoid concurrent writers or querying a partially downloaded file.
4. Size replicas with the 768 MB per-connection database limit, concurrent requests and Streamlit caches in mind. Load-test long attribution queries. Check gateway timeouts against bounded model retries.

## Day 15 decisions and gates

Confirm the competition unlock time, eligible repository owner, dataset redistribution and redaction permissions, approved screenshots and demo identity, hosting provider and region, budget, domain, gateway policy, judge access, Gemini project quota and secret owner. Decide how permitted evaluators obtain the raw export or a restricted snapshot. Audit every file and generated notebook output for private data. Ignore rules alone cannot verify publication rights.

Docker was unavailable during this local audit. The service modes and parsed YAML were tested. Image build, Compose startup, HTTPS, authentication, public URLs, cold starts and external judge tests remain unverified. A fresh public repository, a live application link and a public PDF link are all outstanding.
