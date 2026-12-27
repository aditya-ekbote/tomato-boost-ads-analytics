# Troubleshooting

| Symptom | Check and recovery |
|---|---|
| Missing Python or packages | Use Python 3.11 and the project interpreter. Install `requirements-dev.txt` for tests and studies. Run `python -m pip check` inside the environment. |
| CSV inventory, hash or header failure | Compare `data/raw` with the authorized export. Keep the exact seven file names, preserve bytes and remove unrelated CSVs from the input directory. Investigate changed exports before updating expected counts. |
| Database unavailable or cannot replace file | Close local processes using the file before a rebuild. Check the configured `TOMATO_DB_PATH` and file permissions. Confirm [readiness](http://127.0.0.1:8000/health) before opening an analyst session. |
| Port busy or stale code | The launcher reuses healthy processes. Check `.venv/launcher-logs` and identify the owner of the port. Restart only the intended service after code, data or environment changes. |
| Charts or studies missing | Check `analysis/results` against the snapshot. Rerun the studies in [setup](setup.md) and restart the affected service. The analyst needs both question endpoints. |
| Missing incremental ROAS | Reset all dashboard filters. Only the complete rollout study supports that KPI. A dash also marks an undefined rate. |
| A question requests clarification | Restate the metric, city and ISO dates together. For example, ask “Delivered GMV in Delhi in September”. Unsupported grains should not be silently discarded. |
| Gemini error or quota limit | Check backend secret configuration and model access without printing credentials. Try a named metric locally or set `LLM_PROVIDER=off`. A retry cannot fix missing access or exhausted quota. |
| No viable allocation | Widen the time window, lower minimum samples or raise the concentration cap. Ten campaigns at 5% each cannot absorb a full budget. Keep the displayed feasible bounds. |
| Forecast or alert concerns | Check history length, missing dates, selected city, denominator and actual coverage. Alerts are replays. Filter budget breaches separately from checkout failures. |
| Browser tests skipped | Start all three services, install Chrome and Playwright, then set `TOMATO_BROWSER_TEST=1`. The test saves screenshots locally. |
| Missing INR glyph or preview command | Supply two TrueType fonts with the rupee glyph and verify Poppler is on PATH. See [PDF instructions](../reports/executive_readout_source/README.md). |

If restaurant results show an unexpected identity, stop using the demo and verify its server configuration. Do not use query parameters to select an account.
