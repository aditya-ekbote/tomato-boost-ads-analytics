import sys
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from backend import database
from backend.main import app

client=TestClient(app)


class Charts(unittest.TestCase):
    def test_specs(self):
        for q,kind in [("GMV","kpi"),("Weekly GMV in August","line"),("Top 3 cities by CTR","ranking"),
                        ("Spend by city","bar"),("Compare GMV in May vs June","grouped"),
                        ("What share of orders were cancelled, and what share failed at payment?","composition"),
                        ("How does incremental ROAS compare with sales ROAS?","interval"),
                        ("Why did GMV fall in week 21?","line")]:
            with self.subTest(q=q),patch.object(database,"run",wraps=database.run) as run:
                r=client.post("/api/visualize",json={"question":q}).json()
                self.assertEqual(r["charts"][0]["kind"],kind)
                self.assertTrue(r["rows"])
                self.assertEqual(run.call_count,2 if "supporting_sql" in r else 1)
        for q in ["Delete records","Show sales"]:
            r=client.post("/api/visualize",json={"question":q}).json()
            self.assertFalse(r["charts"] or r["sql"])

    @patch.object(sys,"argv",["app.py"])
    def test_render(self):
        app_test=AppTest.from_file(str(database.ROOT/"frontend/app.py"),default_timeout=50).run()
        app_test.radio[0].set_value("AI analyst").run()
        with patch("frontend.components.analyst.ask",side_effect=lambda q:client.post("/api/visualize",json={"question":q}).json()):
            for q in ["Top 3 cities by CTR","Weekly GMV in August"]:
                app_test.text_input[0].set_value(q)
                next(b for b in app_test.button if b.label=="Ask analyst").click().run()
                self.assertFalse(app_test.exception)
                self.assertTrue(app_test.code and app_test.dataframe and app_test.get("plotly_chart"))
        self.assertEqual(len(app_test.session_state["analyst_history"]),2)
        for page in ["Budget Optimiser","Forecasting","Anomaly Monitor"]:
            app_test.sidebar.radio[0].set_value(page).run()
            if page=="Budget Optimiser":
                next(b for b in app_test.button if b.label=="Run optimisation").click().run()
            self.assertFalse(app_test.exception)
            self.assertTrue(app_test.get("plotly_chart"))

