"""Fetch the approved snapshot once per hosted process, before importing database."""

import hashlib
import logging
import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path
from threading import Lock

import httpx

SHA256 = "581cfa349d6b8e204f7dcc8cb4bb6c6f7dc9d45a2907b56ac47cb50ca4882c39"
_lock = Lock()


def download(repo, token, destination, expected):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*/[A-Za-z0-9][A-Za-z0-9._-]*", repo) or not token:
        raise ValueError("Check HF_DATASET_ID and HF_TOKEN.")
    url = f"https://huggingface.co/datasets/{repo}/resolve/main/tomato.duckdb"
    digest = hashlib.sha256()
    size = 0
    # Redirect URLs can contain temporary storage credentials.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # Never forward the bearer credential to a storage redirect.
    with httpx.Client(timeout=90, trust_env=False) as client:
        headers = {"Authorization": f"Bearer {token}"}
        for _ in range(6):
            with client.stream("GET", url, headers=headers) as response:
                if response.is_redirect:
                    target = response.next_request.url
                    if target.scheme != "https" or target.userinfo:
                        raise ValueError("Unexpected storage redirect")
                    if target.host != "huggingface.co":
                        headers = {}
                    url = target
                    continue
                response.raise_for_status()
                with destination.open("xb") as output:
                    for chunk in response.iter_bytes(256 * 1024):
                        size += len(chunk)
                        if size > 128 * 1024 * 1024:
                            raise ValueError("Unexpected snapshot size")
                        digest.update(chunk)
                        output.write(chunk)
                break
    if digest.hexdigest() != expected:
        raise ValueError("Snapshot verification failed")


@lru_cache(maxsize=1)
def _snapshot(repo):
    folder = Path(tempfile.mkdtemp(prefix="tomato-"))
    part = folder / "snapshot.part"
    final = folder / "tomato.duckdb"
    try:
        download(repo, os.getenv("HF_TOKEN", "").strip(), part, SHA256)
        part.replace(final)
        return final
    finally:
        part.unlink(missing_ok=True)


def prepare():
    repo = os.getenv("HF_DATASET_ID", "").strip()
    if not repo:
        return
    with _lock:
        try:
            os.environ["TOMATO_DB_PATH"] = str(_snapshot(repo))
        except (httpx.HTTPError, OSError, ValueError):
            raise RuntimeError(
                "Private database unavailable. Check HF_DATASET_ID, read access, "
                "tomato.duckdb on main, network access and the snapshot checksum."
            ) from None
        os.environ.setdefault("TOMATO_DB_THREADS", "1")
        os.environ.setdefault("TOMATO_DB_MEMORY", "256MB")
