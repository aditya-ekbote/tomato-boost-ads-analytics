"""Keep model credentials in the analyst process."""

import os
from pathlib import Path

from dotenv import dotenv_values

PROVIDER_KEYS = ("GEMINI_API_KEY", "LLM_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS")


def without_provider_keys(env):
    safe = {key: value for key, value in env.items() if key.upper() not in PROVIDER_KEYS}
    # The launcher already resolved the local settings. Avoid a second .env load.
    safe["PYTHON_DOTENV_DISABLED"] = "1"
    return safe


def configure_dashboard():
    # Direct Streamlit starts do not pass through the Windows launcher.
    for key in PROVIDER_KEYS:
        os.environ.pop(key, None)
    if os.getenv("PYTHON_DOTENV_DISABLED", "").lower() not in {"1", "yes", "true", "t", "y"}:
        settings = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
        for key in ("TOMATO_DB_PATH", "TOMATO_RESTAURANT_ID", "TOMATO_DEMO_MODE", "TOMATO_API_URL"):
            if settings.get(key) is not None:
                os.environ.setdefault(key, settings[key])
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
