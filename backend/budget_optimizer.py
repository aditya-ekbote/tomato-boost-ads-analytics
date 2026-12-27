"""Retrospective campaign scenarios. All bounds and transfers use integer paise."""

import numpy as np
import pandas as pd
from . import database, agent

OBJECTIVES = ["Attributed GMV", "Attributed orders", "Attributed ROAS", "Cost per attributed order"]
RISKS = {"Conservative": 0.10, "Balanced": 0.20, "Aggressive": 0.35}
KEYS = ["campaign", "restaurant_id", "city", "cuisine"]
SUM = ["spend", "clicks", "impressions", "credited", "revenue", "capacity"]


def history():
    prefix = agent.read(agent.MODEL["sources"]["credit"]["attribution"]).split(", totals AS")[0]
    with database.connect() as db:
        return db.sql(
            prefix
            + """, totals AS (
            SELECT campaign_id,click_ts::date as day_,count(*) credited,sum(items_value_inr) revenue
            FROM credited JOIN clean.ad_clicks USING(click_id) GROUP BY ALL)
            SELECT d.date AS day_,d.campaign_id campaign,d.restaurant_id,d.city,r.cuisine,
                   d.clicks,d.impressions,d.spend_inr spend,d.daily_budget_inr capacity,
                   coalesce(t.credited,0) credited,coalesce(t.revenue,0) revenue,d.in_schedule
            FROM analysis.campaign_day d JOIN clean.restaurants r USING(restaurant_id)
            LEFT JOIN totals t ON d.campaign_id=t.campaign_id AND d.date=t.day_
            ORDER BY day_,campaign"""
        ).df()


def rates(t):
    for col, num, den, scale in [
        ("roas", "revenue", "spend", 1),
        ("cpc", "spend", "clicks", 1),
        ("ctr", "clicks", "impressions", 100),
        ("conversion", "credited", "clicks", 100),
        ("cpa", "spend", "credited", 1),
    ]:
        t[col] = scale * t[num] / t[den].replace(0, np.nan)
    return t


def prepare(data, start, end, cities=(), cuisines=(), min_clicks=100, min_days=14):
    # Leave a full day for matching delivered orders.
    end = min(pd.Timestamp(end), data.day_.max() - pd.Timedelta(days=1))
    d = data[data.day_.between(pd.Timestamp(start), end) & data.in_schedule.eq(True)].copy()
    for key, allowed in [("city", cities), ("cuisine", cuisines)]:
        if allowed:
            d = d[d[key].isin(allowed)]
    valid = (
        d[KEYS + SUM].notna().all(axis=1) & np.isfinite(d[SUM]).all(axis=1) & d[SUM].ge(0).all(axis=1)
    )
    d = d[valid & ~d.duplicated(["campaign", "day_"], keep=False)].copy()
    d["week"] = d.day_ - pd.to_timedelta(d.day_.dt.weekday, unit="D")
    weekly = rates(d.groupby(KEYS + ["week"])[SUM].sum().reset_index())
    t = rates(d.groupby(KEYS)[SUM].sum().reset_index())
    t["days"] = t.campaign.map(d.groupby("campaign").day_.nunique())
    t["weeks"] = t.campaign.map(weekly.groupby("campaign").roas.count())
    t["roas_sd"] = t.campaign.map(weekly.groupby("campaign").roas.std())
    t["coverage"] = t.days / max(1, (end - pd.Timestamp(start)).days + 1)
    keep = (
        (t.days >= min_days)
        & (t.clicks >= min_clicks)
        & (t.weeks >= 2)
        & (t.spend > 0)
        & (t.capacity > 0)
        & (t.spend <= t.capacity)
    )
    return t[keep].reset_index(drop=True), weekly


def allocate(
    t,
    budget=None,
    objective=OBJECTIVES[0],
    risk="Balanced",
    max_change=0.35,
    minimum=0,
    concentration=0.10,
):
    if t.empty:
        raise ValueError("No campaigns qualify. Widen the period or lower sample minimums.")
    if objective not in OBJECTIVES or risk not in RISKS:
        raise ValueError("Choose a listed objective and scenario.")
    if (
        not np.isfinite(t[SUM + ["roas_sd"]]).all().all()
        or (t[SUM] < 0).any().any()
        or (t.spend <= 0).any()
    ):
        raise ValueError("Missing or invalid campaign observations.")
    if budget is None:
        budget = t.spend.sum()
    if (
        not np.isfinite([budget, minimum, concentration, max_change]).all()
        or budget <= 0
        or minimum < 0
        or not 0 < concentration <= 1
        or not 0 <= max_change <= 1
    ):
        raise ValueError("Check budget and constraint ranges.")
    target = int(round(budget * 100))
    current = np.rint(t.spend.to_numpy() * 100).astype("int64")
    change = min(max_change, RISKS[risk])
    lo = np.maximum(np.ceil(current * (1 - change) - 1e-6), np.ceil(minimum * 100)).astype("int64")
    hi = np.floor(
        np.minimum.reduce(
            [
                current * (1 + change),
                t.capacity.to_numpy() * 100,
                np.full(len(t), target * concentration),
            ]
        )
        + 1e-6
    ).astype("int64")
    if (lo > hi).any():
        raise ValueError(
            f"{sum(lo > hi)} campaigns have conflicting floors and caps. Raise the concentration cap or lower the minimum."
        )
    if not lo.sum() <= target <= hi.sum():
        raise ValueError(
            f"Feasible spend under these bounds is ₹{lo.sum() / 100:,.2f}–₹{hi.sum() / 100:,.2f}. Adjust budget or limits."
        )
    # Assume smaller returns on extra spend, with a further drop above a 10% increase.
    y = "revenue" if objective in (OBJECTIVES[0], OBJECTIVES[2]) else "credited"
    weight = t.clicks / (t.clicks + 300)
    base = t[y] / t.spend
    score = (weight * base + (1 - weight) * t[y].sum() / t.spend.sum()).to_numpy()
    cuts = [lo, np.clip(current, lo, hi), np.clip((current * 11) // 10, lo, hi), hi]
    blocks = []
    for left, right, marginal in zip(cuts, cuts[1:], (1, 0.80, 0.55)):
        blocks.extend((score[i] * marginal, i, int(size)) for i, size in enumerate(right - left) if size)
    # Fund each minimum first, then assign the rest to the best available returns.
    out = lo.copy()
    remaining = target - lo.sum()
    for _, i, size in sorted(blocks, key=lambda item: -item[0]):
        add = min(size, remaining)
        out[i] += add
        remaining -= add
        if not remaining:
            break
    r = t.copy()
    r["recommended"] = out / 100
    r["change"] = (out - current) / 100
    r["floor"], r["cap"] = lo / 100, hi / 100
    r["daily_average"] = r.recommended / r.days
    r["score"] = score
    initial = np.maximum(0, (current * 11) // 10 - current) / 100
    effective = (
        r.change.clip(upper=0)
        + 0.80 * np.minimum(r.change.clip(lower=0), initial)
        + 0.55 * (r.change - initial).clip(lower=0)
    )
    for field in ("revenue", "credited"):
        adjusted = weight * t[field] / t.spend + (1 - weight) * t[field].sum() / t.spend.sum()
        r["estimated_" + field] = (t[field] + effective * adjusted).clip(lower=0)
    r["scenario"] = risk
    r["objective"] = objective
    return r


def scenarios(t, **kwargs):
    if t.empty:
        raise ValueError("No eligible campaigns for this period.")
    rows = []
    details = []
    for name in ["Current", *RISKS]:
        if name == "Current":
            r = t.assign(
                recommended=t.spend,
                change=0.0,
                estimated_revenue=t.revenue,
                estimated_credited=t.credited,
            )
        else:
            try:
                r = allocate(t, risk=name, **kwargs)
            except ValueError as exc:
                rows.append(dict(scenario=name, status=str(exc)))
                continue
            details.append(r)
        g = r.estimated_revenue.sum()
        o = r.estimated_credited.sum()
        b = r.recommended.sum()
        rows.append(
            dict(
                scenario=name,
                status="OK",
                current=t.spend.sum(),
                recommended=b,
                moved=min(r.change.clip(lower=0).sum(), -r.change.clip(upper=0).sum()),
                net_change=b - t.spend.sum(),
                historical_gmv=t.revenue.sum(),
                estimated_gmv=g,
                gmv_change=g - t.revenue.sum(),
                historical_orders=t.credited.sum(),
                estimated_orders=o,
                orders_change=o - t.credited.sum(),
                attributed_roas=g / b,
                cpa=b / o if o else np.nan,
                weighted_weekly_roas_sd=np.average(r.roas_sd, weights=r.recommended),
            )
        )
    return pd.DataFrame(rows), pd.concat(details, ignore_index=True) if details else pd.DataFrame()


def backtest(d):
    split = d.day_.max() - pd.Timedelta(days=28)
    train, _ = prepare(d, d.day_.min(), split - pd.Timedelta(days=2))
    test, _ = prepare(d, split, d.day_.max(), min_days=7, min_clicks=30)
    r = allocate(train).merge(test[["campaign", "roas"]], on="campaign", suffixes=("", "_later"))
    return dict(
        split=str(split.date()),
        trained=len(train),
        matched=len(r),
        rank_correlation=r.score.corr(
            r.roas_later, method=lambda x, y: np.corrcoef(pd.Series(x).rank(), pd.Series(y).rank())[0, 1]
        ),
        increased_later_roas=r.loc[r.change > 0, "roas_later"].median(),
        reduced_later_roas=r.loc[r.change < 0, "roas_later"].median(),
    )
