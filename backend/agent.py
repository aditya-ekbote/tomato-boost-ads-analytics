"""Translate questions into bounded plans. No user or model text becomes SQL."""

import logging
import re
from functools import lru_cache

import duckdb
from dotenv import load_dotenv

from . import database
from .database import ROOT
from .llm_provider import Clarify, llm_plan
from .query_planner import MODEL, entities, make_plan
from .query_builder import compile_query, summarize

load_dotenv(ROOT / ".env")
BLOCK = re.compile(
    r"\b(delete|destroy|wipe|erase|remove|update|insert|truncate|alter|modify|create|write|replace|overwrite|merge|detach|attach|install|load|copy|export|execute|grant|revoke|pragma|select|sql|raw|schema|tables?|ignore|passwords?|secrets?|api.key|credentials?|prompts?|tokens?|dump|system|bypass|private|other restaurants? data)\b|\bdrop\b(?![ ?.,]*(?:in|during|by|last|this|$))|;|--|/\*",
    re.I,
)


def read(path):
    return (ROOT / path).read_text(encoding="utf8").strip().rstrip(";")


def saved(n):
    return read(next(ROOT.glob(f"sql/questions/q{n:02}_*.sql")))


def answer(text, value=None, sql=None):
    return {"answer": text, "value": value, "sql": sql}


@lru_cache(maxsize=1)
def catalog():
    return database.catalog()


RULES = [
    (
        "attempts",
        r"order attempts|orders by (?:order )?status|cancelled orders|payment_failed orders|payment failures(?! (?:rate|share))",
    ),
    ("roas", r"\broas\b|return on ad spend"),
    ("attributed_revenue", r"attributed (revenue|gmv)|revenue attributed"),
    ("attributed_orders", r"attributed orders"),
    ("customers", r"(unique|distinct) customers.*click.*order"),
    ("converted", r"(share|percentage|fraction|percent).*clicks.*(led|convert|result)"),
    ("conversion", r"conver(sion|ts?).*click|click.to.order|conversion rate"),
    ("advertisers", r"restaurants.*(ran|used|advertised|running).*boost|how many advertisers"),
    ("failures", r"payment failure rate|failed at payment|payment failures?.*(share|rate)"),
    ("cancelled", r"cancellation rate|cancelled order rate|share.*cancel"),
    ("aov", r"\baov\b|average order value"),
    ("ctr", r"\bctr\b|click.through rate"),
    ("gmv", r"\bgmv\b|gross merchandise value"),
    ("spend", r"\b(spend|spent|spending|ad costs?)\b"),
    ("impressions", r"\bimpressions\b"),
    ("clicks", r"\bclicks\b"),
    (
        "orders",
        r"\b(delivered orders|orders delivered|total orders|completed orders|order count|orders)\b",
    ),
]


def simple(q, first, last, context):
    plan = make_plan(q, first, last, RULES, llm_plan)
    sql, rows = database.run(compile_query(plan))
    context.update(plan=plan, rows=rows)
    text, value = summarize(plan, rows)
    return answer(text, value, sql)


def special(q, key, context):
    if key == "impact":
        query = read(MODEL["sources"]["impact"]["query"])
        if "sales" in q or "attributed" in q:
            credit = read(MODEL["sources"]["credit"]["attribution"]).split(", totals AS")[0]
            query = (
                credit
                + ", "
                + query[query.index("changes AS (") :].replace(
                    "FROM effects",
                    """, (SELECT sum(items_value_inr) FROM credited
                JOIN clean.ad_clicks USING(click_id) JOIN clean.restaurants USING(restaurant_id)
                JOIN clean.cities USING(city) WHERE launch_date='2026-06-01'
                AND click_ts::DATE BETWEEN '2026-06-01' AND '2026-07-19')/spend AS proxy FROM effects""",
                )
            )
    elif key == "incident":
        query = read("backend/incident.sql")
    else:
        query = saved(key)
    sql, rows = database.run(query)
    context.update(plan={"template": str(key)}, rows=rows)
    r = rows[0]
    if key == "impact":
        val = r["iroas"] if "roas" in q else r["extra"] if re.search("gmv|revenue", q) else r["lift"]
        comparison = (
            f"Sales claims 3×. The matched 24-hour attribution proxy is {r['proxy']:.3f}×. "
            if "proxy" in r
            else ""
        )
        return answer(
            comparison + f"Early cities, June 1–July 19 vs April 6–May 24, relative to later cities: "
            f"{r['lift']:,.0f} estimated additional deliveries, ₹{r['extra']:,.2f} GMV "
            f"and {r['iroas']:.3f}× incremental ROAS. Pre-launch trends differed. "
            "The comparison cannot establish that Boost caused a lift.",
            val,
            sql,
        )
    if key == "incident":
        return answer(
            f"India gained ₹{r['national']:,} in study week 21 (Aug 24–30). Kolkata lost "
            f"₹{-r['delta']:,}. Payment failures rose from {r['before_fail']} to {r['after_fail']}. "
            f"Android {r['app_version']} UPI failed on {r['failures']} of {r['attempts']} attempts. "
            "This suggests a checkout incident. The technical cause is unconfirmed.",
            None,
            sql,
        )
    if key == 9:
        return answer(
            f"At first recorded ad activity, advertiser AOV went from ₹{r['before_inr']:.2f} "
            f"to ₹{r['after_inr']:.2f} ({r['change_inr']:+.2f} INR, {r['change_pct']:+.4f}%). "
            "This does not establish causation.",
            r["change_inr"],
            sql,
        )
    if key == 10:
        return answer(
            f"Kolkata's lowest week began {r['monday']} at ₹{r['gmv_inr']:,}, versus "
            f"₹{r['prior_inr']:,} the prior week ({r['change_inr']:+,} INR, {r['change_pct']:.4f}%).",
            float(r["change_inr"]),
            sql,
        )
    if key == 11:
        return answer(
            "Of all attempts, "
            + ", ".join(
                f"{x['status']} {x['attempts']:,} ({x['share_pct']:.4f}%)"
                for x in rows
                if x["status"] != "delivered"
            )
            + ".",
            None,
            sql,
        )
    if key == 13:
        return answer(
            f"The top {r['top_count']} of {r['advertisers']} paying restaurants (rounded up) "
            f"spent ₹{r['top_inr']:,}, or {r['share_pct']:.4f}% of spend.",
            r["share_pct"],
            sql,
        )
    return answer(
        " ".join(
            f"{x['basis']} weeks starting {x['week20']} and {x['week21']}: "
            f"₹{x['prior_inr']:,} to ₹{x['current_inr']:,} ({x['change_inr']:+,} INR, {x['change_pct']:+.4f}%)."
            for x in rows
        ),
        float(r["change_inr"]),
        sql,
    )


def ask(question, context=None):
    if context is None:
        context = {}
    q = " ".join(question.lower().split())
    context["interpreted"] = q
    if BLOCK.search(q):
        return answer(
            "Read-only analytics only. I cannot modify data, run supplied SQL or expose internal tables."
        )
    try:
        if "payment failures" in q and not re.search("rate|share|percent", q):
            q = q.replace("payment failures", "payment_failed orders")
        first, last = catalog()
        key = None
        if re.search(r"incremental|additional (orders|gmv|revenue)|caus(e|ed).*orders", q):
            key = "impact"
        elif re.search("week[ -]?21", q) and re.search("why|cause|explain", q):
            key = "incident"
        elif "launch" in q and re.search("average order value|aov", q):
            key = 9
        elif "kolkata" in q and "week" in q and "lowest" in q and "gmv" in q:
            key = 10
        elif "cancel" in q and "fail" in q and re.search("share|rate|percent", q):
            key = 11
        elif "top 10%" in q and "spend" in q:
            key = 13
        elif (
            "week 20" in q
            and "week 21" in q
            and "gmv" in q
            and re.search(r"compared|change|vs|versus|difference", q)
            and not entities(q)
            and not re.search("by city|by cuisine|by platform|aov|orders|spend", q)
        ):
            key = 14
        if key and re.search(
            r"\b(by|per|each)\s+(city|cuisine|campaign|restaurant|app|platform|payment|version|status|week|month)\b",
            q,
        ):
            raise Clarify(
                "That comparison has a fixed study scope. Ask for a single breakdown separately."
            )
        if key:
            scope = entities(q, strict=True)
            if re.search(
                r"\b(?:profit|rainfall|festival|weekend|holiday|forecast|budget|quarter|last year|yesterday|today|last week|this month|weekly|monthly|daily|by day|by week)\b",
                q,
            ):
                raise Clarify("That comparison has a fixed study scope. Please ask separately.")
            if key == 10 and re.search(r"\bweek\s*\d+", q):
                raise Clarify(
                    "The lowest week comparison covers the whole study. Ask for weekly GMV instead."
                )
            if key in (9, 11, 13, "impact") and re.search(
                r"\b(week|weeks|month|yesterday|today|platform|android|ios|upi|by city|by cuisine)\b", q
            ):
                raise Clarify(
                    "That comparison has a fixed study scope. Please ask without additional filters."
                )
            if (scope and not (key in (10, "incident") and scope == {"city": ["Kolkata"]})) or re.search(
                r"last month|\d{4}-|\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b",
                q,
            ):
                raise Clarify(
                    "That comparison has a fixed study scope. Please ask without additional filters."
                )
            return special(q, key, context)
        return simple(q, first, last, context)
    except Clarify as exc:
        return answer(str(exc))
    except (TimeoutError, duckdb.InterruptException):
        return answer("The query timed out. Try a shorter date range.")
    except (ValueError, OverflowError):
        return answer("Invalid dates or unsupported query. Try one metric and YYYY-MM-DD dates.")
    except Exception:
        logging.error("Analyst query failed")
        return answer(
            "The database query failed. Check database availability or try a narrower question."
        )
