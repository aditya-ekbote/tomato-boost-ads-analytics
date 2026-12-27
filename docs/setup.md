# Reproduce the analysis

Use Python 3.11, a 64-bit machine and a local working directory with space for the export, database and temporary build. Run from the project root. PowerShell examples use the virtual environment directly. On macOS or Linux create the environment with `python3.11 -m venv .venv` and substitute `.venv/bin/python`.

## 1. Install

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
```

[Runtime dependencies](../requirements.txt) cover the API, dashboards, database, queries and bonus calculations. [Development dependencies](../requirements-dev.txt) additionally include SciPy, Matplotlib and IPython for the studies, Playwright for installed Chrome, and ReportLab and pypdf for the brief. A notebook UI is optional. Use an editor with the project interpreter or install JupyterLab separately. The supplied replay command needs neither a browser nor a notebook server.

## 2. Obtain the data and build

Obtain the authorized India AI Open Round 2 Data Analyst Scale export from the competition organizer. There is no public dataset URL in this project. Keep the original file names and bytes. This snapshot has seven CSVs listed in [export notes](../datasets/README.md). If supplied in an archive, extract them first. Keep the three supplied Markdown specifications under `datasets/`. The build expects exactly the seven CSVs in `data/raw/`. If copies already exist there, skip copying.

```powershell
New-Item -ItemType Directory -Force data/raw | Out-Null
Copy-Item -Path datasets/*.csv -Destination data/raw
.\.venv\Scripts\python.exe database/build_database.py
.\.venv\Scripts\python.exe database/model_checks.py
.\.venv\Scripts\python.exe analysis/run_questions.py
.\.venv\Scripts\python.exe database/tests/business.py
```

Close processes using the database before replacing it on Windows. The builder validates headers and matching source copies, builds a temporary file and replaces the local snapshot only after checks pass. Review `database/data_quality_report.md` locally. It contains example records. The command-line analyses use `database/tomato.duckdb`. Keep `TOMATO_DB_PATH` unset during reproduction to avoid comparing different snapshots.

## 3. Run research and notebooks

```powershell
.\.venv\Scripts\python.exe -X utf8 analysis/incrementality.py
.\.venv\Scripts\python.exe -X utf8 analysis/week21_analysis.py
.\.venv\Scripts\python.exe -X utf8 -m analysis.bonus_runs
.\.venv\Scripts\python.exe -X utf8 -m scripts.verify_readout
```

The first three commands regenerate the study outputs. Alternatively run `python -m scripts.replay_notebooks` using this environment. It executes the Python cells from the five trusted notebooks in independent processes and leaves notebook files unchanged. For interactive work, run all cells top to bottom in [incrementality](../analysis/incrementality.ipynb), [week 21](../analysis/week21_analysis.ipynb), [allocation](../analysis/budget_optimization.ipynb), [forecast](../analysis/forecasting.ipynb) and [alerts](../analysis/anomaly_detection.ipynb). Verification builds a temporary database from the same CSVs without replacing the working file.

## 4. Configure and launch

Create a root `.env` from [.env.example](../.env.example) only if it does not exist. Use `LLM_PROVIDER=off` for local-only questions. For hosted planning set `LLM_PROVIDER=gemini` and provide `GEMINI_API_KEY` through the backend environment. Never add credentials to the template. The optional Ollama adapter uses `LLM_PROVIDER=ollama`. See [API details](api.md).

On Windows double-click [Start Tomato Boost.bat](../Start%20Tomato%20Boost.bat). Add `--no-browser` when running it from a terminal to suppress automatic browser windows. For manual startup use three separate terminals.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8502 -- restaurant
```

Check [readiness](http://127.0.0.1:8000/health), [internal](http://127.0.0.1:8501) and [demo](http://127.0.0.1:8502). Restart processes after changing settings. The launcher reuses healthy listeners.

## 5. Test and regenerate the brief

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
$env:TEST_LLM='1'
$env:TOMATO_BROWSER_TEST='1'
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -X utf8 -m tests.evaluate_analyst
.\.venv\Scripts\python.exe -X utf8 reports/executive_readout_source/build.py
pdftoppm -scale-to 1130 -png reports/executive_readout.pdf reports/executive_readout_preview/page
pdfinfo reports/executive_readout.pdf
```

The first run assumes no test flags. The full run requires installed Chrome, the running services and Gemini access for two generic questions. The independent evaluator has five hosted prompts and overwrites the latest evaluation files. Archived first-pass records remain separate. Poppler supplies the last two commands. See [PDF source notes](../reports/executive_readout_source/README.md). 
