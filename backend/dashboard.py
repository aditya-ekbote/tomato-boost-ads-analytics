"""Read-only dashboard data with separate fixed-account and demo access."""

import os
from itertools import permutations

import pandas as pd

from backend import database, agent

BASE = ["gmv", "orders", "spend", "impressions", "clicks", "credited", "revenue"]
DIMENSIONS = ["city", "cuisine", "restaurant", "campaign"]


def identity():
    rid = os.environ.get("TOMATO_RESTAURANT_ID", "RCHE093").strip()
    if not rid:
        raise PermissionError("Missing restaurant identity")
    return rid


def demo_enabled():
    return os.getenv("TOMATO_DEMO_MODE", "").strip().lower() == "true"


def demo_restaurants():
    if not demo_enabled():
        raise PermissionError("Restaurant switching is disabled")
    with database.connect() as db:
        return db.execute("""
            SELECT restaurant_id, name, city, cuisine FROM clean.restaurants
            ORDER BY name, city, restaurant_id
        """).fetchdf()


def load(role, rid=None):
    if role == "restaurant":
        if not rid or rid != identity():
            raise PermissionError("Restaurant access denied")
    elif role == "demo":
        if not demo_enabled() or not isinstance(rid, str) or not rid.strip():
            raise PermissionError("Restaurant access denied")
        with database.connect() as db:
            if not db.execute("SELECT 1 FROM clean.restaurants WHERE restaurant_id=?", [rid]).fetchone():
                raise PermissionError("Unknown restaurant")
    elif role != "internal" or rid is not None:
        raise PermissionError("Invalid dashboard scope")
    prefix = agent.read(agent.MODEL["sources"]["credit"]["attribution"]).split(", totals AS")[0]
    # Keep sales and ad activity on separate rows so campaigns cannot duplicate sales.
    # Limit the demo to its own orders before matching clicks.
    if rid:
        prefix = prefix.replace("WHERE o.status", "WHERE o.restaurant_id=? AND o.status")
    query = (
        prefix
        + """, credits AS (
        SELECT campaign_id, click_ts::date AS day_, count(*) AS credited,
               sum(items_value_inr) AS revenue
        FROM credited JOIN clean.ad_clicks USING(click_id)
        WHERE (? IS NULL OR restaurant_id=?)
        GROUP BY ALL
    ), facts AS (
        SELECT restaurant_id, order_ts::date AS day_, NULL AS campaign,
               sum(items_value_inr) AS gmv, count(*) AS orders,
               0 AS spend,0 AS impressions,0 AS clicks,0 AS credited,0 AS revenue
        FROM clean.orders WHERE status='delivered' AND (? IS NULL OR restaurant_id=?)
        GROUP BY ALL
        UNION ALL
        SELECT restaurant_id,date,d.campaign_id,0,0,spend_inr,impressions,clicks,
               coalesce(c.credited,0),coalesce(c.revenue,0)
        FROM analysis.campaign_day d LEFT JOIN credits c
          ON d.campaign_id=c.campaign_id AND d.date=c.day_
        WHERE (? IS NULL OR restaurant_id=?)
    )
    SELECT f.*, r.city,r.cuisine,r.name || ' · ' || r.restaurant_id AS restaurant
    FROM facts f JOIN clean.restaurants r USING(restaurant_id)
    WHERE (? IS NULL OR r.restaurant_id=?)"""
    )
    with database.connect() as db:
        data = db.execute(query, ([rid] if rid else []) + [rid, rid] * 4).fetchdf()
        bounds = db.execute("SELECT min(date),max(date) FROM clean.calendar").fetchone()
        if role in ("restaurant", "demo"):
            if set(data.restaurant_id) != {rid}:
                raise PermissionError("No data for the configured restaurant")
            return data, bounds, None, None
        traffic = db.execute("""SELECT city,date AS day_,sum(sessions) AS sessions
                              FROM clean.sessions GROUP BY ALL""").fetchdf()
        study = db.execute(agent.read("backend/impact.sql")).fetchdf().iloc[0]
    return data, bounds, traffic, study


def select(data, start, end, choices):
    d = data[data.day_.between(pd.Timestamp(start), pd.Timestamp(end))]
    for key in DIMENSIONS[:-1]:
        if choices.get(key):
            d = d[d[key].isin(choices[key])]
    if choices.get("campaign"):
        ads = d[d.campaign.isin(choices["campaign"])]
        owners = data.loc[data.campaign.isin(choices["campaign"]), "restaurant_id"]
        d = pd.concat([ads, d[d.restaurant_id.isin(owners) & d.campaign.isna()]])
    return d


def aggregate(d, key=None):
    if key == "week":
        d = d.assign(week=d.day_ - pd.to_timedelta(d.day_.dt.weekday, unit="D"))
    if key is None:
        t = d[BASE].sum().to_frame().T
    else:
        t = d.groupby(key, observed=True)[BASE].sum().reset_index()
    for field, num, den, factor in [
        ("ctr", "clicks", "impressions", 100),
        ("conversion", "credited", "clicks", 100),
        ("roas", "revenue", "spend", 1),
        ("aov", "gmv", "orders", 1),
        ("cpa", "spend", "credited", 1),
    ]:
        t[field] = factor * t[num] / t[den].replace(0, float("nan"))
    return t


def changes(d, key):
    weekly = aggregate(d, key="week")
    if weekly.empty:
        return pd.DataFrame()
    weeks = [pd.Timestamp("2026-08-17"), pd.Timestamp("2026-08-24")]
    parts = [d[d.day_.between(w, w + pd.Timedelta(days=6))].groupby(key).gmv.sum() for w in weeks]
    t = pd.concat(parts, axis=1, keys=["w20", "w21"]).fillna(0)
    return t.assign(change=t.w21 - t.w20).sort_values("change").reset_index()


def bridge(d, traffic):
    # Average all six ways to change traffic, conversion and basket size.
    traffic = traffic[traffic.city.isin(d.city.unique())]
    levels = []
    for w in pd.to_datetime(["2026-08-17", "2026-08-24"]):
        stop = w + pd.Timedelta(days=6)
        sessions = traffic[traffic.day_.between(w, stop)].sessions.sum()
        row = aggregate(d[d.day_.between(w, stop)]).iloc[0]
        if not sessions or not row.orders:
            return None
        levels.append([sessions, row.orders / sessions, row.aov])
    import math

    result = [0.0, 0.0, 0.0]
    for order in permutations(range(3)):
        values = levels[0].copy()
        for i in order:
            before = math.prod(values)
            values[i] = levels[1][i]
            result[i] += (math.prod(values) - before) / 6
    return result


def snapshot(d):
    row = aggregate(d).iloc[0].copy()
    row["advertisers"] = d.loc[(d.clicks > 0) | (d.impressions > 0), "restaurant_id"].nunique()
    return row


def previous(frame, dates, choices, bounds):
    from datetime import timedelta

    start, end = dates
    previous_start = start - (end - start) - timedelta(days=1)
    if previous_start < bounds[0]:
        return None
    stop = start - timedelta(days=1)
    d = select(frame, previous_start, stop, choices)
    if d.empty:
        return None
    return previous_start, stop, snapshot(d)
