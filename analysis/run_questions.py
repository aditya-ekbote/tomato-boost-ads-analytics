"""Run Day 2 read-only. Validate against independent SQL before writing reports."""

import csv
import sys
from pathlib import Path
from math import isclose

root = Path(__file__).resolve().parents[1]
if sys.prefix == sys.base_prefix:
    sys.path.insert(0, str(root / ".deps"))
import duckdb

out = root / "analysis"
db = duckdb.connect(str(root / "database/tomato.duckdb"), read_only=True)
files = sorted((root / "sql/questions").glob("q*.sql"))
assert len(files) == 15
results = {}
for i, f in enumerate(files, 1):
    assert f.name.startswith(f"q{i:02}_")
    results[i] = db.execute(f.read_text(encoding="utf-8-sig")).fetchall()


def one(query):
    return db.execute(query).fetchone()


def total(q, col):
    return sum(row[col] for row in results[q])


def ratio(pct, n, d):
    assert isclose(pct, 100 * float(n) / float(d))


(
    (delivered, gmv),
    (advertisers,),
    (clicks, served, ctr),
    (converted, orders, denom, rate),
    (spent,),
    (value, cost, roas),
) = [results[i][0] for i in range(1, 7)]
assert (delivered, gmv) == one(
    "SELECT sum(delivered),sum(delivered_items_inr) FROM analysis.orders_city_day"
)
assert (clicks, served, spent) == one(
    "SELECT sum(clicks),sum(impressions),sum(spend_inr) FROM analysis.campaign_day"
)
assert (clicks, spent) == one(
    "SELECT count(distinct click_id),sum(cost_inr::decimal(18,2)) FROM raw.ad_clicks"
)
assert (
    advertisers
    == one("""SELECT count(*) FROM (
    SELECT restaurant_id FROM clean.ad_clicks UNION
    SELECT restaurant_id FROM clean.ad_impressions JOIN clean.campaigns USING(campaign_id)
    WHERE impressions > 0)""")[0]
)
assert clicks == denom == total(7, 2) == total(8, 1)
assert served == total(7, 1) and total(8, 2) == orders and total(8, 4) == advertisers
ratio(ctr, clicks, served)
ratio(rate, converted, clicks)
for city, impressions, n, pct in results[7]:
    ratio(pct, n, impressions)
for cuisine, n, k, pct, restaurants in results[8]:
    ratio(pct, k, n)
assert cost == spent and isclose(roas, float(value / cost))

# Check the latest eligible click independently, keeping ties visible.
sensitivity = db.execute("""
WITH events AS (
    SELECT customer_id,restaurant_id,click_ts,min(click_id) AS id,count(*) AS ties
    FROM clean.ad_clicks GROUP BY ALL
), nearest AS (
    SELECT o.order_id,o.customer_id,o.items_value_inr,e.id,e.ties,
           o.order_ts - e.click_ts AS elapsed
    FROM (SELECT * FROM clean.orders WHERE status='delivered') o
    ASOF JOIN events e ON o.restaurant_id=e.restaurant_id
      AND o.customer_id=e.customer_id AND o.order_ts>e.click_ts
)
SELECT hours, count(DISTINCT id), count(DISTINCT order_id), count(DISTINCT customer_id),
       sum(items_value_inr)
FROM nearest CROSS JOIN (VALUES (1),(24),(168)) h(hours)
WHERE ties=1 AND elapsed <= hours * INTERVAL '1 hour'
GROUP BY hours ORDER BY hours
""").fetchall()
customers = results[15][0][0]
assert sensitivity[1][1:] == (converted, orders, customers, value)
late = one("SELECT count(*) FROM clean.ad_clicks WHERE click_ts >= '2026-10-04'")[0]
basis, count, shifted, before, after, delta, change = results[9][0]
assert count == advertisers and basis == "first_activity"
ratio(change, delta, before)
assert one("""WITH first_day AS (
    SELECT restaurant_id,min(date) AS start_day FROM clean.ad_impressions
    JOIN clean.campaigns USING(campaign_id) WHERE impressions>0 GROUP BY restaurant_id
)
SELECT avg(if(order_ts::date<start_day,items_value_inr,NULL)),
       avg(if(order_ts::date>=start_day,items_value_inr,NULL))
FROM clean.orders JOIN first_day USING(restaurant_id) WHERE status='delivered'""") == (before, after)
weeks = db.execute("""SELECT date_trunc('week',order_ts)::date,
    sum(items_value_inr),sum(items_value_inr) FILTER (WHERE city='Kolkata'),count(distinct city)
    FROM clean.orders WHERE status='delivered' GROUP BY 1 ORDER BY 1""").fetchall()
assert len(weeks) == 26 and sum(w[1] for w in weeks) == gmv
assert all(w[3] == 9 for w in weeks)
assert sorted((w[0], w[2]) for w in weeks) == sorted((w[0], w[3]) for w in results[10])
for label, d1, d2, cities, first, second, diff, pct in results[14]:
    pair = (
        weeks[19:21] if label == "study" else [w for w in weeks if w[0].isocalendar().week in (20, 21)]
    )
    assert [(d1, first), (d2, second)] == [w[:2] for w in pair] and cities == 9
    ratio(pct, diff, first)
low, previous, old, new, fall, decline = results[10][0]
assert old == next(w[2] for w in weeks if w[0] == previous)
ratio(decline, fall, old)
attempts = total(11, 1)
assert attempts == one("SELECT count(distinct order_id) FROM raw.orders")[0]
for status, n, pct in results[11]:
    ratio(pct, n, attempts)
rid, name, city, paid = results[12][0]
top, n, part, whole, share = results[13][0]
ranking = db.execute("""SELECT restaurant_id,sum(spend_inr) AS amount FROM analysis.campaign_day
    GROUP BY restaurant_id ORDER BY amount DESC,restaurant_id""").fetchall()
assert ranking[0] == (rid, paid) and len(ranking) == n == advertisers and top == (n + 9) // 10
assert sum(x[1] for x in ranking[:top]) == part and whole == spent
ratio(share, part, whole)
print("All 15 queries executed. Independent checks passed.")

winner, imp, city_clicks, city_pct = results[7][0]
best, volume, credited, conv, merchants = results[8][0]
_, cancel, cp = results[11][0]
_, failed, fp = results[11][2]
_, _, _, _, w20, w21, move, growth = results[14][0]
_, _, _, _, iso20, iso21, iso_diff, iso_pct = results[14][1]
answers = [
    (
        "Total GMV",
        f"₹{gmv:,.2f}",
        f"Sum item value on {delivered:,} delivered orders before subtracting discounts, excluding fees, cancelled and payment_failed. Working definition.",
    ),
    (
        "Restaurants running Boost",
        f"{advertisers:,} restaurants",
        "Count distinct restaurant IDs with served impressions or clicks, including early activity.",
    ),
    (
        "Overall CTR",
        f"{ctr:.4f}%",
        f"{clicks:,} clicks divided by {served:,} served impressions across the entire period.",
    ),
    (
        "Clicks leading to an order",
        f"{converted:,} of {clicks:,} clicks ({rate:.4f}%)",
        f"Count each converting click once across {orders:,} delivered orders. Provisional 24h last click at the same restaurant by the same customer.",
    ),
    (
        "Actual ad spend",
        f"₹{spent:,.2f}",
        "Sum cost_inr on all recorded clicks, including early and over-budget charges.",
    ),
    (
        "Sales-reported ROAS",
        f"Sales claims 3×. Estimated attributed ROAS {roas:.4f}×",
        f"₹{value:,.2f} delivered item value credited by 24h last click / ₹{spent:,.2f} total spend. Sales methodology unverified. No incremental return inferred.",
    ),
    (
        "Highest city CTR",
        f"{winner} · {city_pct:.4f}%",
        f"{city_clicks:,} clicks / {imp:,} served impressions. Rank by ratio of city totals.",
    ),
    (
        "Best cuisine conversion",
        f"{best} · {conv:.4f}%",
        f"{credited:,} attributed delivered orders / {volume:,} clicks across {merchants} restaurants. Provisional 24h last click, allowing multiple orders per click.",
    ),
    (
        "Advertiser AOV after launch",
        f"₹{before:,.2f} → ₹{after:,.2f} (−₹{abs(delta):,.2f}, {change:+.3f}%)",
        f"Pooled delivered orders at {count} restaurants, split at first observed ad activity, launch day included after. Timing, seasonality and mix can confound the comparison.",
    ),
    (
        "Lowest Kolkata GMV week",
        f"24–30 Aug 2026 · ₹{new:,.0f}, down ₹{abs(fall):,.0f} ({decline:.3f}%)",
        f"17–23 Aug was ₹{old:,.0f}. Compare the lowest of 26 Monday–Sunday delivered GMV totals with its preceding week.",
    ),
    (
        "Cancellation and payment failure",
        f"cancelled {cancel:,} ({cp:.4f}%), payment_failed {failed:,} ({fp:.4f}%)",
        f"Each status count divided by all {attempts:,} unique attempts, including delivered orders.",
    ),
    (
        "Highest spender",
        f"{name} ({rid}), {city} · ₹{paid:,.2f}",
        "Rank restaurants by total recorded click charges.",
    ),
    (
        "Top 10% spend share",
        f"{share:.4f}% · ₹{part:,.2f} of ₹{whole:,.2f}",
        f"Rank by spend descending. Round 10% of {n} paying restaurants up to {top}. Break ties by restaurant ID ascending.",
    ),
    (
        "All-India GMV, weeks 20 → 21",
        f"₹{w20:,.0f} → ₹{w21:,.0f} (+₹{move:,.0f}, {growth:+.4f}%)",
        f"All nine cities, study weeks 17–23 and 24–30 Aug. Divide change by week 20. ISO alternative 11–17 and 18–24 May gives ₹{iso20:,.0f} → ₹{iso21:,.0f} (−₹{abs(iso_diff):,.0f}, {iso_pct:+.4f}%).",
    ),
    (
        "Distinct converting customers",
        f"{customers:,} customers",
        "Count distinct customers across all credited delivered orders, same restaurant and customer, strictly after click within the provisional 24h window.",
    ),
]
headers = ["Question", "Answer", "SQL file", "Explanation"]
rows = [
    [f"Q{i}. {q}", a, f.relative_to(root).as_posix(), e]
    for i, ((q, a, e), f) in enumerate(zip(answers, files), 1)
]
with (out / "business_questions_results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerows([headers, *rows])


def table(head, data):
    return "\n".join(
        "| " + " | ".join(map(str, row)) + " |" for row in [head, ["---"] * len(head), *data]
    )


for row in rows:
    row[2] = f"[{Path(row[2]).name}](../{row[2]})"
report = [
    "# Tomato Boost · 6 April to 4 October 2026 · IST",
    f"**Attributed ROAS is {roas:.2f}× under a 24-hour rule.** The export cannot verify Sales’ 3× methodology or tell us how many orders would have happened anyway. Kolkata lost ₹{abs(fall):,.0f} in study week 21 while national GMV rose ₹{move:,.0f}.",
    table(headers, rows),
    "## Q7 · City CTR",
    table(
        ["City", "Served impressions", "Clicks", "CTR"],
        [[a, f"{b:,}", f"{c:,}", f"{d:.4f}%"] for a, b, c, d in results[7]],
    ),
    "## Q8 · Cuisine conversion",
    table(
        ["Cuisine", "Clicks", "Attributed orders", "Orders / clicks", "Restaurants with clicks"],
        [[a, f"{b:,}", f"{c:,}", f"{d:.4f}%", e] for a, b, c, d, e in results[8]],
    ),
    "## What changes with the attribution window?",
    "The [ads specification](../datasets/metric_spec.md) leaves the window, revenue basis, impression type and order eligibility open. We use [Day 1 conventions](../database/metric_definitions.md). For each delivered order with a customer ID, credit the latest strictly earlier click by that customer at the same restaurant within the inclusive window. Skip ties at the latest timestamp. No platform filter. Every recorded click stays in the denominator.",
    table(
        ["Window", "Converted clicks", "Delivered orders", "Unique customers", "Attributed GMV", "ROAS"],
        [
            [f"{h} h", f"{k:,}", f"{o:,}", f"{u:,}", f"₹{v:,.0f}", f"{v / spent:.4f}×"]
            for h, k, o, u, v in sensitivity
        ],
    ),
    f"At 24 hours, {orders - converted:,} additional orders share a credited click with another order. Q4 measures the share of clicks converting. Q8 counts every credited order. The window comparison uses the same spend and observation cutoff, so longer windows have more incomplete follow-up.",
    "## Interpretation and data limits",
    f"- No restaurant go-live timestamp exists. First served impression or click is the earliest observable exposure. For {shifted} advertisers this differs from scheduled start. Using scheduled dates gives ₹{results[9][1][3]:.2f} before and ₹{results[9][1][4]:.2f} after ({results[9][1][6]:+.3f}%). Orders weight the averages, so high-volume restaurants contribute more. Voluntary participation, unequal observation periods, promotions and seasonality prevent causal interpretation.",
    "- Study week 1 begins Monday 6 April. Study week 21 coincides with Kolkata’s minimum. ISO week 21 is in May. The spec does not settle numbering. Neither comparison identifies the cause.",
    f"- The [quality audit](../database/data_quality_summary.md) reconciled 1,200 duplicate order IDs and 369 raw city aliases. The 382 delivered orders without customer IDs contribute to GMV but cannot be matched. The {late:,} final-day clicks lack full 24-hour follow-up. No direct click-to-order link exists.",
    "- Included 368 pre-schedule clicks, of which 36 precede city launch. Charges exceeded daily budgets on 1,408 campaign days. Billing corrections and budget history are unavailable.",
    "## Verification",
    "Run `python analysis/run_questions.py` from the project root. The script reads the existing DuckDB file without writing to it. It reconciles GMV and weekly values against orders, spend against raw charges and daily totals, CTR against city volumes, and advertiser counts against the union of impression and click activity. An independent ASOF join reproduces the 24-hour counts and attributed value. Percentage checks use unrounded inputs.",
]
(out / "business_questions_results.md").write_text("\n\n".join(report) + "\n", encoding="utf-8")
