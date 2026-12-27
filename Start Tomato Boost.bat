@echo off
setlocal
cd /d "%~dp0"
title Tomato Boost Launcher
if not exist ".venv\Scripts\python.exe" (
    echo Project Python environment missing. See README.md for installation.
    pause
    exit /b 1
)
rem Run the embedded launcher with the project's own Python interpreter.
".venv\Scripts\python.exe" -c "import sys,pathlib; exec(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8').rsplit('# Python launcher begins here',1)[1])" "%~f0" %*
if errorlevel 1 (
    echo Check the messages above and the launcher logs in .venv.
    pause
    exit /b 1
)
exit /b 0
# Python launcher begins here
import json
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path
from urllib.request import build_opener, ProxyHandler
from importlib.util import find_spec
modules = ["streamlit","pandas","numpy","duckdb","plotly","fastapi","uvicorn","sqlglot","yaml","httpx","dotenv","pydantic"]
missing = [name for name in modules if find_spec(name) is None]
if missing:
    sys.exit("Missing packages: "+", ".join(missing)+". Run .venv/Scripts/python.exe -m pip install -r requirements.txt")
from dotenv import load_dotenv

load_dotenv('.env')
if os.getenv("LLM_PROVIDER","gemini")=="gemini" and os.getenv("ANALYST_LLM")!="off":
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY")) or not find_spec("google") or not find_spec("google.genai"):
        print("Gemini configuration or SDK missing. Named metrics remain available.")
base = 'http://127.0.0.1:'
http = build_opener(ProxyHandler({}))
logs = Path('.venv/launcher-logs')
logs.mkdir(exist_ok=True)
if not Path(os.getenv('TOMATO_DB_PATH') or 'database/tomato.duckdb').is_file():
    sys.exit('Missing configured DuckDB file. See README.md for the database setup.')

def ready(port, path):
    try:
        with http.open(base + str(port) + path, timeout=1) as response:
            if path == '/openapi.json':
                return {'/api/ask','/api/visualize'} <= json.load(response)['paths'].keys()
            if path == '/api/tags':
                return 'models' in json.load(response)
            return response.read().strip() == b'ok'
    except (OSError, ValueError, KeyError):
        return False

def ensure(name, port, path, command):
    if ready(port, path):
        print(name, 'already running on', port)
        return
    with socket.socket() as probe:
        probe.settimeout(1)
        if probe.connect_ex(('127.0.0.1', port)) == 0:
            raise RuntimeError(f'Port {port} is busy. Check the existing service and retry.')
    print('Starting', name, flush=True)
    log = logs / f'{port}.log'
    child_env = None
    if port != 8000:
        from backend.runtime import without_provider_keys
        child_env = without_provider_keys(os.environ)
    with log.open('ab') as output:
        process = subprocess.Popen(command, env=child_env, stdin=subprocess.DEVNULL, stdout=output,
                                   stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if ready(port, path):
            return
        if process.poll() is not None:
            break
        time.sleep(.4)
    raise RuntimeError(f'{name} did not start. See {log}')

if os.getenv('LLM_PROVIDER','gemini').lower()=='ollama' and os.getenv('ANALYST_LLM','auto') != 'off' and os.getenv('OLLAMA_URL',base+'11434/api/generate') in (
        base+'11434/api/generate','http://localhost:11434/api/generate'):
    ollama = shutil.which('ollama') or str(Path(os.environ['LOCALAPPDATA'])/'Programs/Ollama/ollama.exe')
    try:
        ensure('Ollama',11434,'/api/tags',[ollama,'serve'])
    except (RuntimeError,OSError) as error:
        print('Ollama unavailable. Built-in questions still work.',error)

python = sys.executable
try:
    ensure('AI analyst',8000,'/openapi.json',
           [python,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000'])
    for port, name in [(8501,'Internal dashboard'),(8502,'Restaurant demo')]:
        command = [python,'-m','streamlit','run','frontend/app.py','--server.address','127.0.0.1',
                   '--server.headless','true','--server.port',str(port)]
        if port == 8502:
            command.extend(['--','restaurant'])
        ensure(name,port,'/_stcore/health',command)
except (RuntimeError,OSError) as error:
    sys.exit(str(error))

print('Ready:',base+'8000/')
if '--no-browser' not in sys.argv:
    os.startfile(base+'8000/')
