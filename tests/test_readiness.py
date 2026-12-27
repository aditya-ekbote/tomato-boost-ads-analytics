import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import yaml
from backend.database import ROOT
from backend.main import app
from scripts.serve import command


class Readiness(unittest.TestCase):
    def test_dashboard_environment(self):
        import os
        from backend.runtime import configure_dashboard, without_provider_keys, PROVIDER_KEYS

        env = dict.fromkeys(PROVIDER_KEYS, "test-only")
        env["TOMATO_DEMO_MODE"] = "true"
        child = without_provider_keys(env)
        self.assertFalse(set(child).intersection(PROVIDER_KEYS))
        self.assertEqual(child["TOMATO_DEMO_MODE"], "true")
        self.assertEqual(child["PYTHON_DOTENV_DISABLED"], "1")
        self.assertIn("GEMINI_API_KEY", env)
        with patch.dict(os.environ, env, clear=True), patch("backend.runtime.dotenv_values", return_value={
            "GEMINI_API_KEY": "test-only", "TOMATO_RESTAURANT_ID": "RCHE093", "TOMATO_DEMO_MODE": "false"
        }):
            configure_dashboard()
            self.assertFalse(set(os.environ).intersection(PROVIDER_KEYS))
            self.assertEqual(os.environ["TOMATO_RESTAURANT_ID"], "RCHE093")
            self.assertEqual(os.environ["TOMATO_DEMO_MODE"], "true")

    def test_home_rejects_embedded_login(self):
        with patch.dict("os.environ", TOMATO_INTERNAL_URL="https://:test@ads.example"):
            with self.assertRaises(ValueError):
                TestClient(app).get("/")

    def test_landing_page(self):
        client = TestClient(app)
        with patch.dict("os.environ", TOMATO_INTERNAL_URL="https://ads.example/",
                        TOMATO_RESTAURANT_URL="https://portal.example"):
            response = client.get("/")
            self.assertIn("frame-ancestors 'none'", response.headers["content-security-policy"])
            page = response.text
        for link in ("https://ads.example/", "https://ads.example/?view=analyst",
                     "https://portal.example/", "/report.pdf", "/executive.pdf"):
            self.assertIn(f'href="{link}"', page)
        for path in ("/report.pdf", "/executive.pdf"):
            response = client.get(path)
            self.assertEqual(response.headers["content-type"], "application/pdf")
            self.assertTrue(response.content.startswith(b"%PDF"))

    def test_ready_and_failure(self):
        client=TestClient(app)
        self.assertEqual(client.get("/health").json(),{"status":"ready"})
        with patch("backend.database.connect",side_effect=OSError("sensitive detail")):
            response=client.get("/health")
            self.assertEqual(response.status_code,503)
            self.assertEqual(response.json(),{"status":"unavailable"})

    def test_service_modes(self):
        self.assertIn("backend.main:app",command({}))
        self.assertIn("8900",command(dict(PORT="8900",TOMATO_SERVICE="internal")))
        for env in [dict(TOMATO_SERVICE="restaurant"),dict(TOMATO_SERVICE="typo"),dict(PORT="99999")]:
            with self.assertRaises(ValueError):
                command(env)
        self.assertEqual(command(dict(TOMATO_SERVICE="restaurant",TOMATO_RESTAURANT_ID="RCHE093"))[-2:],["--","restaurant"])

    def test_configuration(self):
        services=yaml.safe_load((ROOT/"compose.example.yml").read_text())["services"]
        self.assertEqual(set(services),{"internal","restaurant","api"})
        for name,svc in services.items():
            self.assertTrue(svc["volumes"][0]["read_only"])
            self.assertTrue(svc["ports"][0].startswith("127.0.0.1:"))
            if name!="api":
                self.assertNotIn("GEMINI_API_KEY",svc["environment"])

