# Pre-submission security and repository review

**Local checks passed. Public hosting and data release remain pending.** No project repository, remote, upload or deployment was created. No API key was printed or replaced.

## What changed

- The Windows launcher removes Gemini, Google and generic model credentials from dashboard and optional local model child environments. Direct Streamlit startup selects the four required Tomato settings and disables repeated dotenv loading. The API retains provider access. Processes sharing the same Windows account can still read local files. Use separate service identities and inject credentials only into the API when hosting.
- Streamlit hides uncaught exception details from visitors. The landing page restricts browser resource loading, prevents framing and rejects dashboard URLs containing login details. The evaluator routes and response format are unchanged.
- Git exclusions cover the raw export, database, local credentials, logs, caches, environment and local previews. Two old root preview images were moved to the ignored tmp/local-previews folder. The container context lists only runtime files, selected study outputs and both PDFs.
- The [quality summary](../database/data_quality_summary.md) retains counts and cleaning decisions without sample rows or example order IDs. The full local profile stays excluded. No source CSV, database, notebook or metric was rewritten.

## Evidence

| Check | Outcome |
|---|---|
| Candidate files | 241 files. No matches for the configured secret, private path, credential, large file or source identifier checks. |
| Dependency consistency | pip check found no broken requirements. |
| Database | 117 checks, 0 blocking failures. Eight review categories cover repeated raw orders, missing customers, early delivery and budget exceptions. |
| Business answers | 15 SQL results independently verified. |
| Automated tests | 40 offline tests passed. The 8 browser cases skipped during offline discovery passed separately in local Chrome. |
| Analyst | 47 of 47 offline regression cases passed, including the API contract. Hosted model quality was not re-evaluated. |
| Startup | The Windows launcher restarted all three loopback services. Browser tests covered navigation, downloads, filters, mobile layout, simulated account switching and analyst responses. |

## Repeat before staging

Run these commands in the project environment from the project root.

```powershell
.\.venv\Scripts\python.exe scripts/audit_repository.py
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe database/model_checks.py
.\.venv\Scripts\python.exe database/tests/business.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

The scanner uses Git's ignore rules. Before a project repository exists it uses disposable metadata in a temporary directory. It checks working files, including tracked paths once Git exists. It never stages anything. It compares candidate bytes with local credential values, scans common token formats, checks notebook errors and extracts PDF text. It does not inspect historical commits, staged blobs separately, or text visible only in images. Review the staged diff and images separately before any push.

## Outstanding for Day 15

1. Confirm permission to share the brief, simulated restaurant names, campaign recommendations, screenshots, notebooks and other derived data. The demo allows any visitor to switch simulated accounts. Fixed mode is not authentication. Keep the source export and snapshot private.
2. Docker and a dependency advisory scanner were unavailable locally. Validate the image, runtime mounts and dependency advisories before hosting. Package consistency alone does not rule out known vulnerabilities.
3. Configure HTTPS destinations, request limits, provider quotas and monitoring. Verify the allowed evaluator access and the public question endpoint. Use a fresh browser session to test both PDFs and dashboards outside the local machine. The current links use loopback addresses.
