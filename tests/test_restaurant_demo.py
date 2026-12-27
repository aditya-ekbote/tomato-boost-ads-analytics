import os
import sys
import unittest
from datetime import date
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from backend import dashboard as dash, database
from frontend.components.views import fmt


@patch.dict(os.environ, TOMATO_DEMO_MODE="true", TOMATO_RESTAURANT_ID="RCHE093")
@patch.object(sys, "argv", ["app.py", "restaurant"])
class RestaurantDemo(unittest.TestCase):
    def portal(self):
        app = AppTest.from_file(str(database.ROOT / "frontend/app.py"), default_timeout=40).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.radio)
        self.assertIn("RCHE093", app.subheader[0].value)
        return app

    def test_access(self):
        for rid in [None, "", "unknown", "RCHE093' OR TRUE"]:
            with self.assertRaises(PermissionError):
                dash.load("demo", rid)
        with self.assertRaises(PermissionError):
            dash.load("restaurant", "RBEN001")
        for flag in ("false", "", "typo"):
            with patch.dict(os.environ, TOMATO_DEMO_MODE=flag):
                with self.assertRaises(PermissionError):
                    dash.demo_restaurants()
                with self.assertRaises(PermissionError):
                    dash.load("demo", "RBEN001")
                self.assertFalse(self.portal().selectbox)

    def test_filters_and_sessions(self):
        a = self.portal()
        dates = (date(2026, 8, 1), date(2026, 8, 31))
        a.date_input[0].set_value(dates).run()
        a.selectbox[0].select("Ahmedabad").run()
        a.selectbox[1].select("Chinese").run()
        directory = dash.demo_restaurants()
        expected = directory.query("city == 'Ahmedabad' and cuisine == 'Chinese'")
        self.assertEqual(a.selectbox[2].options, [
            f"{r.name} · {r.city} · {r.restaurant_id}" for r in expected.itertuples()
        ])
        a.selectbox[2].select("RAHM000").run()
        self.assertIn("No Boost activity", a.info[0].value)
        self.assertEqual(a.metric[2].value, "—")
        b = self.portal()
        a.run()
        self.assertIn("RAHM000", a.subheader[0].value)
        self.assertEqual(tuple(a.date_input[0].value), dates)
        self.assertNotEqual(a.metric[0].value, b.metric[0].value)
        a.button[0].click().run()
        self.assertIn("RCHE093", a.subheader[0].value)

    def test_cards_against_source_sql(self):
        app = self.portal()
        for rid in ("RBEN001", "RAHM000", "RCHE093"):
            app.selectbox[2].select(rid).run()
            self.assertIn(rid, app.subheader[0].value)
            with database.connect() as db:
                row = db.execute("""
                    WITH taps AS (SELECT * FROM clean.ad_clicks WHERE restaurant_id=?),
                    sales AS (SELECT * FROM clean.orders WHERE restaurant_id=? AND status='delivered'),
                    latest AS (
                        SELECT order_id, items_value_inr, click_ts
                        FROM sales JOIN taps USING(customer_id)
                        WHERE click_ts < order_ts AND order_ts <= click_ts + interval '24 hours'
                        QUALIFY click_ts=max(click_ts) OVER (PARTITION BY order_id)
                    ), credited AS (
                        SELECT order_id, max(items_value_inr) amount FROM latest
                        GROUP BY order_id HAVING count(*)=1
                    ), totals AS (
                        SELECT (SELECT coalesce(sum(cost_inr),0) FROM taps) spend,
                               coalesce(sum(amount),0) revenue,
                               (SELECT coalesce(sum(impressions),0) FROM clean.ad_impressions
                                JOIN clean.campaigns USING(campaign_id) WHERE restaurant_id=?) impressions,
                               (SELECT count(*) FROM taps) clicks, count(*) credited,
                               (SELECT sum(items_value_inr) FROM sales) gmv FROM credited
                    )
                    SELECT spend, revenue, revenue/nullif(spend,0) roas, impressions, clicks,
                           100.*clicks/nullif(impressions,0) ctr, credited,
                           100.*credited/nullif(clicks,0) conversion, spend/nullif(credited,0) cpa, gmv
                    FROM totals
                """, [rid]*3).fetchdf().iloc[0]
            self.assertEqual([m.value for m in app.metric], [fmt(k,v) for k,v in row.items()])
