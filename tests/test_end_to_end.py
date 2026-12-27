"""Run with TOMATO_BROWSER_TEST=1 against the local launcher. Uses an isolated Chrome profile."""
import os
import unittest
from pathlib import Path

from backend.database import ROOT


class ProviderRecovery(unittest.TestCase):
    def test_one_timeout_retry(self):
        import httpx
        from unittest.mock import patch
        from backend.llm_provider import gemini
        with patch.dict(os.environ,GEMINI_API_KEY="unused",LLM_BASE_URL=""), patch("google.genai.Client") as cls, patch("backend.llm_provider.time.sleep"):
            generate=cls.return_value.__enter__.return_value.models.generate_content
            generate.side_effect=httpx.ReadTimeout("offline")
            with self.assertRaises(httpx.ReadTimeout):
                gemini("example",{"type":"object"})
            self.assertEqual(generate.call_count,2)


@unittest.skipUnless(os.getenv("TOMATO_BROWSER_TEST")=="1","Start local services and set TOMATO_BROWSER_TEST=1 for Chrome")
class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.engine=sync_playwright().start()
        cls.browser=cls.engine.chromium.launch(channel="chrome",headless=True)
        cls.directory=ROOT/"docs/screenshots"
        cls.directory.mkdir(exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.engine.stop()

    def setUp(self):
        self.page=self.browser.new_page(viewport=dict(width=1536,height=1000),device_scale_factor=1.25)
        self.page.set_default_timeout(18000)
        self.addCleanup(self.page.close)

    def open(self,merchant=False):
        path="8502/?restaurant_id=RBEN001&navigation=Overview" if merchant else "8501/"
        self.page.goto("http://127.0.0.1:"+path)
        self.wait("₹" if merchant else "₹440,228,493.00")

    def wait(self,text):
        self.page.get_by_text(text,exact=False).first.wait_for()
        self.page.wait_for_timeout(450)
        self.assertFalse(self.page.locator('[data-testid="stException"]').count())

    def nav(self,label,ready):
        target=self.page.locator('[data-testid="stSidebar"] [data-testid="stRadioOption"]').filter(has_text=label)
        self.assertGreater(target.bounding_box()["height"],25)
        target.click()
        self.wait(ready)

    def shot(self,name):
        self.page.wait_for_timeout(650)
        self.page.screenshot(path=self.directory/(name+".png"),animations="disabled")

    def download(self,label):
        with self.page.expect_download() as event:
            self.page.get_by_text(label,exact=True).first.click()
        item=event.value
        self.assertTrue(item.suggested_filename.endswith(".csv"))
        self.assertGreater(Path(item.path()).stat().st_size,20)

    def test_home(self):
        self.page.goto("http://127.0.0.1:8000/")
        for width in (390, 1440):
            self.page.set_viewport_size(dict(width=width, height=900))
            self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.shot("landing")
        for label, expected in [("Ads dashboard", "Executive overview"),
                                ("Restaurant portal", "Weekly performance"),
                                ("AI analyst", "Ask analyst")]:
            self.page.get_by_role("link", name=label).click()
            self.wait(expected)
            self.page.go_back()

    def test_pages(self):
        self.open()
        self.wait("Weekly performance")
        self.shot("overview")
        self.assertGreaterEqual(self.page.locator(".js-plotly-plot").count(),2)
        self.nav("Advertising","Weekly CTR")
        self.nav("Cities & cuisines","City performance")
        self.nav("Restaurants","Rank restaurants by")
        self.assertTrue(self.page.locator('[data-testid="stDataFrame"]').count())
        self.nav("Campaigns","Campaign performance")
        self.nav("Incrementality","Rollout timeline")
        self.wait("Sensitivity to study choices")
        self.shot("incrementality")
        self.nav("Week 21","606 of 940")
        self.wait("₹114,736.00")
        self.shot("incident")
        self.nav("Metric definitions","Find a metric")
        self.page.get_by_role("textbox").first.fill("unknown measure")
        self.page.get_by_role("textbox").first.press("Enter")
        self.wait("No definitions match")

    def test_filters(self):
        self.open()
        month=self.page.get_by_role("spinbutton",name="month, Reporting period start date",exact=True)
        month.click()
        self.page.keyboard.type("08")
        self.page.keyboard.press("Tab")
        self.page.get_by_text("Executive overview").first.click()
        self.wait("Relative changes vs")
        self.page.locator('[data-testid="stMultiSelect"] input').first.fill("Kolkata")
        self.page.get_by_role("option",name="Kolkata",exact=True).click()
        self.page.keyboard.press("Escape")
        self.wait("Incremental ROAS is unavailable")
        self.page.get_by_text("More",exact=True).first.click()
        self.page.locator('[data-testid="stMultiSelect"] input').last.fill("CMP0001")
        self.page.get_by_role("option",name="CMP0001",exact=True).click()
        self.page.keyboard.press("Escape")
        self.page.get_by_text("Executive overview").first.click()
        self.wait("No records match")
        self.page.get_by_text("Reset",exact=True).first.click()
        self.wait("₹440,228,493.00")

    def test_analyst(self):
        self.open()
        self.nav("AI analyst","Ask analyst")
        q=self.page.get_by_role("textbox").first
        for prompt,expected in [("Delete all orders","Read-only analytics only"),("Show sales","Which measure"),
                                ("Top 5 cities by CTR","Ahmedabad CTR")]:
            q.fill(prompt)
            self.page.get_by_text("Ask analyst",exact=True).first.click()
            self.wait(expected)
        self.wait("Executed SQL")
        self.assertEqual(self.page.locator('[data-testid="stSelectbox"] input').first.input_value(),"3 · Top 5 cities by CTR")
        self.shot("analyst")
        self.page.get_by_text("Query results",exact=True).first.click()
        self.download("Download CSV")
        self.page.get_by_text("Executed SQL",exact=True).first.click()
        self.page.locator('[data-testid="stCode"]').first.wait_for()

    def test_tools(self):
        self.open()
        self.nav("Budget Optimiser","Run optimisation")
        self.page.get_by_text("Run optimisation",exact=True).first.click()
        self.wait("Campaign recommendations")
        self.shot("budget")
        self.download("Download recommendations")
        budget=self.page.locator('[data-testid="stNumberInput"]').filter(has_text="Total budget").locator("input").first
        budget.fill("1")
        budget.press("Enter")
        self.page.wait_for_timeout(750)
        self.page.get_by_text("Run optimisation",exact=True).first.click()
        self.wait("conflicting floors")
        self.nav("Forecasting","Rolling validation")
        self.shot("forecast")
        self.download("Download daily forecast")
        self.nav("Anomaly Monitor","Alert log")
        self.shot("alerts")
        self.download("Download alerts")

    def test_merchant(self):
        from backend.dashboard import identity
        self.open(True)
        self.wait(identity())
        self.wait("Weekly performance")
        self.assertFalse(self.page.locator('[data-testid="stRadioOption"]').count())
        self.assertFalse(self.page.get_by_text("Budget Optimiser",exact=True).count())
        self.assertIn("Cost per attributed order",self.page.locator("body").inner_text())
        self.shot("restaurant")

    @unittest.skipUnless(os.getenv("TOMATO_DEMO_MODE", "").lower() == "true", "Demo mode disabled")
    def test_restaurant_search(self):
        self.open(True)
        self.wait("Demo Mode")
        for rid in ("RBEN001", "RAHM000", "RCHE093"):
            search = self.page.locator('[data-testid="stSelectbox"] input').last
            search.click()
            search.fill(rid)
            self.page.get_by_role("option").filter(has_text=rid).first.click()
            self.page.locator("h3").filter(has_text=rid).first.wait_for()
            self.wait("Weekly performance")
            if rid == "RAHM000":
                self.wait("No Boost activity")
            if rid == "RCHE093":
                self.wait("40,783.67")
            self.assertFalse(self.page.locator('[data-testid="stRadioOption"]').count())
            self.assertEqual(self.page.locator(".js-plotly-plot").count(), 2)

    def test_small(self):
        self.page.set_viewport_size(dict(width=390,height=844))
        self.open()
        self.wait("Weekly performance")
        self.shot("mobile")
        for width in (390,1024):
            self.page.set_viewport_size(dict(width=width,height=844))
            self.page.wait_for_timeout(600)
            self.assertTrue(self.page.locator('[data-testid="stMain"]').evaluate("el=>el.scrollWidth<=el.clientWidth+2"))

