"""Single service entry point for a future isolated container."""
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def command(env):
    service=env.get("TOMATO_SERVICE","api")
    ports={"api":8000,"internal":8501,"restaurant":8502}
    if service not in ports:
        raise ValueError("Unknown TOMATO_SERVICE")
    port=int(env.get("PORT",ports[service]))
    if not 1<=port<=65535:
        raise ValueError("Invalid PORT")
    host=env.get("TOMATO_HOST","127.0.0.1")
    cmd=[sys.executable,"-m"]
    if service=="api":
        return cmd+["uvicorn","backend.main:app","--host",host,"--port",str(port)]
    if service=="restaurant" and not env.get("TOMATO_RESTAURANT_ID","").strip():
        raise ValueError("Set a fixed TOMATO_RESTAURANT_ID")
    return cmd+["streamlit","run","frontend/app.py","--server.headless=true",
                "--server.address",host,"--server.port",str(port)]+(["--","restaurant"] if service=="restaurant" else [])


if __name__=="__main__":
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    if os.getenv("HF_DATASET_ID"):
        from backend.snapshot import prepare
        try:
            prepare()
        except RuntimeError as error:
            sys.exit(str(error))
        os.environ.pop("HF_TOKEN", None)
        os.environ.pop("HF_DATASET_ID", None)
    if os.getenv("RAILWAY_PROJECT_ID") or os.getenv("RAILWAY_ENVIRONMENT_ID"):
        os.environ.setdefault("TOMATO_RATE_PER_MINUTE", "60")
        os.environ.setdefault("TOMATO_HOST", "0.0.0.0")
    if not Path(os.environ.get("TOMATO_DB_PATH") or "database/tomato.duckdb").is_file():
        sys.exit("Mount the approved DuckDB snapshot before startup.")
    args=command(os.environ)
    os.execv(sys.executable,args)

