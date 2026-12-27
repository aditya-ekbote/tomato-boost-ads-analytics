"""Deployment regression checks using local data and simulated HTTPS responses."""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend import snapshot
from backend.database import ROOT
from backend.main import AnalystLimit, app


class HostedTests(unittest.TestCase):
    def test_download(self):
        def server(request):
            if request.url.host == "huggingface.co":
                self.assertEqual(request.headers.get("Authorization"), "Bearer fake")
                return httpx.Response(302, headers={"Location": "https://storage.example/file"})
            self.assertNotIn("Authorization", request.headers)
            return httpx.Response(200, content=b"test snapshot")

        client = httpx.Client(transport=httpx.MockTransport(server))
        with tempfile.TemporaryDirectory() as folder, patch("backend.snapshot.httpx.Client", return_value=client):
            file = Path(folder) / "test"
            snapshot.download("demo/test", "fake", file, hashlib.sha256(b"test snapshot").hexdigest())
            self.assertEqual(file.read_bytes(), b"test snapshot")

    def test_missing_and_corrupt(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, HF_DATASET_ID="demo/test", HF_TOKEN=""):
            with patch.object(snapshot.tempfile, "mkdtemp", return_value=folder):
                with self.assertRaisesRegex(RuntimeError, "Private database unavailable"):
                    snapshot.prepare()
                os.environ["HF_TOKEN"] = "example-only"
                client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=b"wrong")))
                with patch("backend.snapshot.httpx.Client", return_value=client):
                    with self.assertRaises(RuntimeError) as result:
                        snapshot.prepare()
                self.assertNotIn("example-only", str(result.exception))
                self.assertFalse(list(Path(folder).iterdir()))

    def test_cache_and_local_fallback(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, HF_DATASET_ID="", TOMATO_DB_PATH="local"):
            snapshot.prepare()
            self.assertEqual(os.environ["TOMATO_DB_PATH"], "local")
            os.environ["HF_DATASET_ID"] = "demo/cache-test"
            with patch.object(snapshot.tempfile, "mkdtemp", return_value=folder), patch.object(
                snapshot, "download", side_effect=lambda repo, token, path, digest: path.write_bytes(b"ok")
            ) as fetch:
                try:
                    snapshot.prepare()
                    snapshot.prepare()
                    fetch.assert_called_once()
                    self.assertEqual(Path(os.environ["TOMATO_DB_PATH"]).read_bytes(), b"ok")
                finally:
                    snapshot._snapshot.cache_clear()

    def test_rate(self):
        client = TestClient(AnalystLimit(app, 1))
        body = {"question": "Delete orders"}
        with patch("backend.main.monotonic", side_effect=[1, 2, 62]):
            self.assertEqual(client.post("/api/ask", json=body).status_code, 200)
            busy = client.post("/api/visualize", json=body)
            self.assertEqual(busy.status_code, 429)
            self.assertIn("retry-after", busy.headers)
            self.assertEqual(set(busy.json()), {"answer", "value", "sql"})
            self.assertEqual(client.get("/health").status_code, 200)
            self.assertEqual(client.post("/api/ask", json=body).status_code, 200)

    @patch.dict(os.environ, HF_DATASET_ID="", TOMATO_DEMO_MODE="true", TOMATO_RESTAURANT_ID="RCHE093")
    def test_cloud_entries(self):
        restaurant = AppTest.from_file(str(ROOT/"streamlit_restaurant.py"), default_timeout=60)
        restaurant.query_params["view"] = "analyst"
        restaurant.run()
        self.assertFalse(restaurant.exception or restaurant.radio)
        self.assertIn("RCHE093", restaurant.subheader[0].value)
        restaurant.selectbox[2].select("RBEN001").run()
        self.assertIn("RBEN001", restaurant.subheader[0].value)
        internal = AppTest.from_file(str(ROOT/"streamlit_internal.py"), default_timeout=60).run()
        self.assertFalse(internal.exception)
        self.assertEqual(internal.radio[0].value, "Overview")
        internal.radio[0].set_value("AI analyst").run()
        self.assertTrue(internal.text_input)
