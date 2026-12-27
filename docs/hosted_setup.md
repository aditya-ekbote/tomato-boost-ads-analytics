# Host the API and two dashboards

Use one Railway service for FastAPI and two public Streamlit Community Cloud apps from the same GitHub repository. Only use an approved snapshot. Anyone with a dashboard link can see the displayed metrics, including restaurant-level results in demo mode. The source database must stay private.

## 1. Railway

1. Create a project from the GitHub repository on branch `main`. Use the repository root, the existing Dockerfile and its default startup command. An initial build without variables may fail. Apply the settings below and redeploy.
2. In the service **Variables** panel, enter these values individually. Replace the owner with your Hugging Face username. Use the ID without a URL or file name. Set the two secrets separately and use **Seal** on each. Never commit them, use them as build arguments or put them in screenshots.

| Railway variable | Value |
|---|---|
| TOMATO_SERVICE | api |
| HF_DATASET_ID | OWNER/tomato-boost-database |
| HF_TOKEN | Private dataset read token |
| LLM_PROVIDER | gemini |
| GEMINI_API_KEY | Gemini key |

3. Leave PORT unset. Railway supplies it. Set the health check path to `/health`. Keep one replica. Apply changes and deploy. Under **Settings → Networking**, choose **Generate Domain**. Check that `https://YOUR-DOMAIN/health` returns `{"status":"ready"}`.
4. From PowerShell, test the evaluator route using the generated domain.

```powershell
$base = "https://YOUR-DOMAIN"
Invoke-RestMethod -Uri "$base/api/ask" -Method Post -ContentType "application/json" -Body '{"question":"What was total GMV?"}'
```

Expect a value of 440228493 and fields answer, value and sql. A named metric works offline and does not confirm Gemini connectivity. Check plan restrictions on outbound access if the download or provider fails. Keep the dataset private even when troubleshooting.

## 2. Streamlit Community Cloud

Create two apps from the same repository and branch. Select Python 3.11 in Advanced settings. Use the following root-level TOML in each app's Secrets panel. Replace placeholders, keep quotes and use the actual Railway URL. The Gemini key stays on Railway.

**Ads dashboard** uses `streamlit_internal.py`.

```toml
HF_DATASET_ID = "OWNER/tomato-boost-database"
HF_TOKEN = "YOUR_READ_TOKEN"
TOMATO_API_URL = "https://YOUR-DOMAIN/api/ask"
```

**Restaurant portal** uses `streamlit_restaurant.py`.

```toml
HF_DATASET_ID = "OWNER/tomato-boost-database"
HF_TOKEN = "YOUR_READ_TOKEN"
TOMATO_RESTAURANT_ID = "RCHE093"
TOMATO_DEMO_MODE = "true"
```

## 3. Finish the landing page

In Railway Variables set `TOMATO_INTERNAL_URL` and `TOMATO_RESTAURANT_URL` to each app's public HTTPS base URL. Apply the changes. Until then the links default to localhost. In a signed-out window check the Railway root URL, dashboard filters, restaurant selector, AI analyst, /report.pdf and /executive.pdf. Submit the Railway root only after all links work.

## Operation

- Each cold process streams tomato.duckdb from the private dataset's main branch, checks the exact SHA-256 in backend/snapshot.py, and opens the result read-only. No volume is required. An updated export requires reviewing the new snapshot and updating its checksum and dependent results. Never skip verification.
- Hosted downloads default to one DuckDB thread and 256 MB per database instance. TOMATO_DB_MEMORY and TOMATO_DB_THREADS override these values. Python and charts consume additional memory. Check the host's actual usage. Local startup without HF_DATASET_ID uses the existing snapshot and defaults.
- The Docker API shares a rolling limit of 60 requests per minute and two simultaneous requests across /api/ask and /api/visualize per worker. Adjust TOMATO_RATE_PER_MINUTE to a positive integer. Excess requests return 429 with Retry-After. Counters reset on restart. Set provider quotas separately.
- Free services may sleep, exhaust credits or restrict network access. Verify cold starts and usage before the evaluation. Do not grant free access to live customer data.
