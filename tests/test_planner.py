"""Extra checks use local DuckDB or mocked providers, with no network required."""
import json
import os
import unittest
from unittest.mock import patch

from backend import agent, database, llm_provider
from backend.sql_validator import validate


class PlanningTests(unittest.TestCase):
    @patch.dict(os.environ, ANALYST_LLM="off")
    def test_breakdowns(self):
        for question, fragments in [
            ("weekly GMV", ["2026-04-06", "16,372,626.00", "20 rows"]),
            ("monthly spend", ["2026-05-01", "2026-06-01"]),
            ("GMV and AOV in Mumbai and Delhi", ["Mumbai Delivered GMV", "Delhi Delivered GMV", "Average order value"]),
            ("bottom 3 cities by CTR", ["Delhi CTR", "Bengaluru CTR"]),
            ("order attempts by status", ["cancelled", "payment_failed", "delivered"]),
            ("payment failures by app version", ["payment_failed", "7.4.0"]),
            ("GMV for Ben Pizza Kitchen 1", ["RBEN001", "468,356.00"]),
            ("ad spend for CMP0001", ["21,848.77"]),
            ("Compare June vs July GMV", ["2026-06-01", "2026-07-31", "%"]),
            ("CTR last week", ["2026-09-21", "2026-09-27"]),
            ("How does incremental ROAS compare with sales ROAS?", ["2.994", "0.528"]),
            ("Which campaign generated the most attributed orders?", ["CMP0161"]),
        ]:
            with self.subTest(question=question):
                result=agent.ask(question)
                self.assertTrue(result["sql"],result["answer"])
                for fragment in fragments:
                    self.assertIn(fragment,result["answer"])

    def test_segments(self):
        with database.connect() as db:
            ref=db.execute("""SELECT count(*) FROM clean.orders WHERE platform='android'
                AND payment_method='UPI' AND app_version='7.4.0' AND status='payment_failed'
                AND city='Kolkata' AND order_ts::DATE BETWEEN '2026-08-24' AND '2026-08-30'""").fetchone()[0]
        self.assertEqual(agent.ask("payment failures in Kolkata Android 7.4.0 UPI week 21")["value"],ref)

    @patch.dict(os.environ, ANALYST_LLM="off")
    def test_unsupported(self):
        for q in ["London GMV","French cuisine GMV","GMV in Delhi and London","GMV by gender","GMV for CMP0001","CTR on Android",
                  "GMV for desktop","GMV before June","Top 21 cities by GMV","GMV for RABC999",
                  "Compare revenue","How is Boost performing?","What happened last week?",
                  "Show conversion","Which restaurant is best?","GMV and spend","GMV excluding Delhi",
                  "incremental ROAS by city","GMV on 2026-04-01", "GMV week 20-21"]:
            with self.subTest(q=q):
                self.assertIsNone(agent.ask(q)["sql"])

    def test_invalid_joins(self):
        for sql in ["SELECT * FROM clean.orders","SELECT city FROM clean.ad_clicks",
                    "SELECT count(*) FROM clean.orders CROSS JOIN clean.ad_clicks",
                    "SELECT count(*) FROM clean.orders JOIN clean.ad_clicks USING(restaurant_id)",
                    "SELECT count(*) FROM clean.orders JOIN clean.restaurants ON 1=1"]:
            with self.subTest(sql=sql), self.assertRaises(ValueError):
                validate(sql)

    @patch.dict(os.environ, ANALYST_LLM="auto",LLM_PROVIDER="gemini",GEMINI_API_KEY="",LLM_API_KEY="")
    def test_missing_key(self):
        self.assertIn("not configured",agent.ask("How many sponsored taps?")["answer"])
        self.assertIsNotNone(agent.ask("GMV")["value"])

    @patch.dict(os.environ, ANALYST_LLM="auto",LLM_PROVIDER="gemini")
    def test_provider_validation(self):
        good=dict(action="query",metrics=["clicks"],groups=[],filters=["restaurant_id=0"],
                  periods=["2026-04-06/2026-10-04"],aggregation="total",direction="desc",limit=20)
        with patch.object(llm_provider,"gemini") as provider:
            for invalid in [dict(metrics=["arbitrary"]),dict(filters=[]),dict(limit=200),dict(sql="SELECT 1"),
                            dict(periods=[]),dict(action="clarify")]:
                provider.return_value=json.dumps({**good,**invalid})
                self.assertIsNone(agent.ask("Sponsored taps for RCHE093")["sql"])
            provider.return_value=json.dumps(good)
            result=agent.ask("Sponsored taps for RCHE093")
            self.assertIn("RCHE093",result["sql"])
            self.assertNotIn("rche093",provider.call_args.args[0].lower())
            provider.side_effect=TimeoutError("sensitive detail")
            result=agent.ask("Sponsored taps?")
            self.assertIsNone(result["sql"])
            self.assertNotIn("sensitive detail",result["answer"])

    @patch.dict(os.environ, ANALYST_LLM="auto",LLM_PROVIDER="ollama")
    def test_local_adapter(self):
        with patch.object(llm_provider,"ollama",return_value="{}") as provider:
            self.assertIsNone(agent.ask("Sponsored taps?")["sql"])
            provider.assert_called_once()

