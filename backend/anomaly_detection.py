"""Local end-of-day replay. No incident identifiers or dates in the detectors."""

import numpy as np
import pandas as pd
from . import database, forecasting as fc, budget_optimizer as budget

GUIDE = {
    "gmv": "Compare sessions, delivery conversion, AOV, cancellations and checkout failures.",
    "orders": "Check traffic, restaurant availability and checkout completion.",
    "sessions": "Check acquisition, calendar events and session logging.",
    "conversion": "Check checkout outcomes and restaurant availability.",
    "aov": "Inspect basket size and restaurant mix.",
    "spend": "Inspect pacing, bids and scheduled campaigns.",
    "ctr": "Inspect placements, creative and impression mix.",
    "click_conversion": "Check credited deliveries and click mix after the matching window.",
    "failure": "Check app release, payment gateway and affected restaurant coverage.",
    "cancellation": "Check fulfilment, menu availability and delivery times.",
    "overrun": "Reconcile daily charges against campaign cap and pacing logs.",
}
RATES = {"conversion", "ctr", "click_conversion", "failure", "cancellation"}


def baseline(d, metric, denom, min_n, direction=-1, floor=0.06):
    # Compare each day with earlier matching weekdays in the same group.
    x = (
        d[["city", "segment", "date", metric, denom]].copy()
        if denom != metric
        else d[["city", "segment", "date", metric]].copy()
    )
    x = x.sort_values("date").reset_index(drop=True)
    x["observed"] = x[metric]
    x["sample"] = x[denom]
    x.loc[x["sample"] < min_n, "observed"] = np.nan
    g = x.groupby(["city", "segment", x.date.dt.weekday])["observed"]
    past = pd.concat([g.shift(i) for i in range(1, 7)], axis=1)
    mid = past.median(axis=1)
    mad = past.sub(mid, axis=0).abs().median(axis=1)
    noise = np.maximum(1.4826 * mad, mid.abs() * floor)
    if metric in RATES:
        noise = np.maximum(
            noise, np.sqrt(mid * (100 - mid).clip(lower=0) / x["sample"].replace(0, np.nan) * 1.25)
        )
    x["expected"] = mid
    x["metric"] = metric
    x["score"] = direction * (x.observed - mid) / noise.replace(0, np.nan)
    return x.loc[
        (past.count(axis=1) >= 4) & x.observed.notna() & mid.gt(0),
        ["date", "city", "segment", "metric", "observed", "expected", "sample", "score"],
    ]


def payments():
    with database.connect() as db:
        return db.sql("""SELECT order_ts::date as date,city,platform,app_version,payment_method,
            count(*) attempts,count(*) FILTER(WHERE status='payment_failed') failed,
            count(distinct restaurant_id) restaurants,
            count(distinct restaurant_id) FILTER(WHERE status='payment_failed') affected
            FROM clean.orders GROUP BY ALL ORDER BY date""").df()


def peers(p):
    x = p.copy()
    total = x.groupby(["date", "city"])[["attempts", "failed"]].transform("sum")
    # New app versions may have no history, so compare with other attempts in the city.
    other = total.attempts - x.attempts
    x["expected"] = 100 * (total.failed - x.failed + 0.5) / (other + 1)
    x["observed"] = 100 * x.failed / x.attempts.replace(0, np.nan)
    x["score"] = (x.observed - x.expected) / np.sqrt(
        x.expected * (100 - x.expected) * (1 / x.attempts.clip(lower=1) + 1 / other.clip(lower=1))
    )
    x["segment"] = x.platform + " / " + x.app_version + " / " + x.payment_method
    x["metric"] = "failure"
    x["sample"] = x.attempts
    return x[(x.attempts >= 40) & (other >= 100) & (x.failed >= 6) & (x.observed - x.expected >= 4)]


def candidates():
    d = fc.panel()
    d["segment"] = "City"
    d["conversion"] = 100 * d.orders / d.sessions.replace(0, np.nan)
    d["aov"] = d.gmv / d.orders.replace(0, np.nan)
    d["failure"] = 100 * d.failed / d.attempts.replace(0, np.nan)
    d["cancellation"] = 100 * d.cancelled / d.attempts.replace(0, np.nan)
    d["ctr"] = 100 * d.clicks / d.impressions.replace(0, np.nan)
    ads = budget.history().rename(columns={"day_": "date"})
    credit = ads.groupby(["date", "city"]).credited.sum().reset_index()
    d = d.merge(credit, on=["date", "city"], how="left")
    d["click_conversion"] = 100 * d.credited / d.clicks.replace(0, np.nan)
    frames = []
    for metric, den, n, direction, floor in [
        ("gmv", "attempts", 100, -1, 0.055),
        ("orders", "attempts", 100, -1, 0.05),
        ("sessions", "sessions", 500, -1, 0.05),
        ("aov", "orders", 100, -1, 0.035),
        ("conversion", "sessions", 500, -1, 0.05),
        ("failure", "attempts", 100, 1, 0.1),
        ("cancellation", "attempts", 100, 1, 0.1),
        ("spend", "impressions", 1000, -1, 0.10),
        ("ctr", "impressions", 1000, -1, 0.05),
        ("click_conversion", "clicks", 150, -1, 0.05),
    ]:
        f = baseline(d, metric, den, n, direction, floor)
        if metric == "click_conversion":
            f["date"] += pd.Timedelta(days=1)
            f = f[f.date <= d.date.max()]
        frames.append(f)
    # Sales can be split by restaurant and cuisine. Sessions cannot.
    with database.connect() as db:
        restaurant = db.sql("""SELECT order_ts::date as date,o.city,r.cuisine,o.restaurant_id,
            count(*) attempts,sum(IF(status='delivered',items_value_inr,0)) gmv
            FROM clean.orders o JOIN clean.restaurants r USING(restaurant_id) GROUP BY ALL""").df()
    for key, n in [("cuisine", 40), ("restaurant_id", 15)]:
        x = restaurant.groupby(["city", "date", key])[["attempts", "gmv"]].sum().reset_index()
        x["segment"] = key + " / " + x[key]
        frames.append(baseline(x, "gmv", "attempts", n, -1, 0.12))
    p = payments()
    frames.append(peers(p))
    over = ads[ads.in_schedule & (ads.capacity > 0) & (ads.spend > ads.capacity)].copy()
    over["segment"] = over.campaign
    over["metric"] = "overrun"
    over["sample"] = over.clicks
    over["expected"] = over.capacity
    over["observed"] = over.spend
    over["score"] = 3 + 10 * (over.spend / over.capacity - 1)
    frames.append(over)
    cols = ["date", "city", "segment", "metric", "observed", "expected", "sample", "score"]
    return pd.concat([f[cols] for f in frames], ignore_index=True), p


def detect(x, threshold=3, critical=5):
    if not 0 < threshold < critical:
        raise ValueError("Critical threshold must exceed warning threshold.")
    a = x[(x.score >= threshold) & (x.observed != x.expected)].copy()
    keys = ["city", "metric", "segment"]
    a = a.sort_values(["date", *keys]).drop_duplicates(["date", *keys])
    a["id"] = a.date.dt.strftime("%Y%m%d") + "-" + a.city + "-" + a.metric + "-" + a.segment
    a["repeat"] = a.groupby(keys).date.diff().dt.days.eq(1)
    a["severity"] = np.where(a.score >= critical, "Critical", "Warning")
    a["deviation"] = a.observed - a.expected
    a["change"] = np.where(
        a.metric.isin(RATES), a.deviation, 100 * a.deviation / a.expected.replace(0, np.nan)
    )
    a["unit"] = np.where(a.metric.isin(RATES), "pp", "%")
    a["investigate"] = a.metric.map(GUIDE)
    a["impact"] = np.where(a.metric.isin(RATES), a.deviation * a["sample"] / 100, a.deviation)
    a["impact_unit"] = a.metric.map(
        dict(
            gmv="INR",
            aov="INR/order",
            orders="orders",
            sessions="sessions",
            conversion="deliveries",
            failure="failed attempts",
            cancellation="cancellations",
            ctr="clicks",
            click_conversion="credited orders",
            spend="INR",
            overrun="INR",
        )
    )
    return a.reset_index(drop=True)


def investigate(x, p):
    city = x[x.segment.eq("City")].copy()
    city["deviation"] = city.observed - city.expected
    # Each attempt belongs to one payment group and is already in the city total.
    q = p.copy()
    ref = city[city.metric == "failure"][["date", "city", "expected"]]
    q = q.merge(ref, on=["date", "city"])
    q["excess_failures"] = q.failed - q.attempts * q.expected / 100
    q["failure_pct"] = 100 * q.failed / q.attempts.replace(0, np.nan)
    q["contribution_rank"] = q.groupby(["date", "city"]).excess_failures.rank(
        ascending=False, method="first"
    )
    return city, q.sort_values(["date", "city", "contribution_rank"])
