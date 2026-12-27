"""Calendar-only daily forecasts and chronological prediction-error replay."""

import numpy as np
import pandas as pd
from .database import connect

METRICS = {
    "gmv": "Delivered GMV",
    "orders": "Delivered orders",
    "sessions": "Sessions",
    "spend": "Spend",
    "clicks": "Clicks",
    "conversion": "Deliveries / sessions (%)",
    "failure": "Payment failure (%)",
}
RATES = {"conversion", "failure"}
MODELS = ["Last", "Seasonal naive", "Mean 28d", "Weekday mean", "Calendar ridge"]
HORIZONS = (7, 14, 28)
TOTALS = [
    "gmv",
    "orders",
    "attempts",
    "failed",
    "cancelled",
    "sessions",
    "spend",
    "clicks",
    "impressions",
]


def panel():
    with connect() as db:
        return db.sql("""WITH traffic AS (SELECT city,date,sum(sessions) sessions FROM clean.sessions GROUP BY ALL),
            ads AS (SELECT city,date,sum(spend_inr) spend,sum(clicks) clicks,sum(impressions) impressions
                  FROM analysis.campaign_day GROUP BY ALL)
            SELECT city,date,rain_mm,is_festival,launch_date,delivered_items_inr gmv,delivered AS orders,
            attempts,payment_failed failed,cancelled,sessions,coalesce(spend,0) spend,
            coalesce(clicks,0) clicks,coalesce(impressions,0) impressions
            FROM clean.calendar JOIN clean.cities USING(city)
            LEFT JOIN analysis.orders_city_day USING(city,date) LEFT JOIN traffic USING(city,date)
            LEFT JOIN ads USING(city,date) ORDER BY date,city""").df()


def series(data, city="India", weekly=False):
    d = data if city == "India" else data[data.city == city]
    if d.empty or d[TOTALS].isna().any().any() or d.duplicated(["city", "date"]).any():
        raise ValueError("Missing or duplicate observations in the selected history.")
    daily = d.groupby("date")
    if not daily.size().eq(d.city.nunique()).all():
        raise ValueError("Incomplete city coverage.")
    t = daily[TOTALS].sum()
    if not (
        t.index.is_monotonic_increasing
        and t.index.is_unique
        and len(t) == (t.index.max() - t.index.min()).days + 1
    ):
        raise ValueError("Missing calendar dates.")
    if weekly:
        t = t.resample("W-MON", closed="left", label="left").sum()
    t["conversion"] = 100 * t.orders / t.sessions.replace(0, np.nan)
    t["failure"] = 100 * t.failed / t.attempts.replace(0, np.nan)
    return t


def predict(y, h, metric):
    # With no missing dates, every seventh observation falls on the same weekday.
    z = y[-56:]
    idx = np.arange(len(z) + h)
    x = np.column_stack([np.ones(len(idx)), (idx - len(z)) / 28, np.eye(7)[idx % 7]])
    a = x[: len(z)]
    coef = np.linalg.solve(a.T @ a + np.diag([0, 10] + [0.5] * 7), a.T @ z)
    pred = np.vstack(
        [
            np.repeat(z[-1], h),
            np.resize(z[-7:], h),
            np.repeat(z[-28:].mean(), h),
            np.resize(z[-28:].reshape(4, 7).mean(axis=0), h),
            x[len(z) :] @ coef,
        ]
    )
    return pred.clip(0, 100 if metric in RATES else None)


def intervals(pred, errors, metric):
    # Group past errors by week ahead so each interval uses more observations.
    widths = np.zeros((2, *pred.shape))
    for start in range(0, pred.shape[-1], 7):
        sample = errors[:, :, start : start + 7]
        widths[:, :, start : start + 7] = np.quantile(
            abs(sample), [0.80, 0.95], axis=(0, 2), method="higher"
        )[:, :, None]
    return np.maximum(pred - widths, 0), np.minimum(pred + widths, 100 if metric in RATES else np.inf)


def forecast(t, metric, h=14, model="Auto"):
    if metric not in METRICS or h not in HORIZONS or model not in ["Auto", *MODELS]:
        raise ValueError("Unsupported metric, horizon or model.")
    if len(t) < 140 or not (
        t.index.is_monotonic_increasing
        and t.index.is_unique
        and len(t) == (t.index.max() - t.index.min()).days + 1
    ):
        raise ValueError("Need 140 or more consecutive daily observations.")
    y = t[metric].to_numpy(float)
    if not np.isfinite(y).all() or (y[-56:] > 0).sum() < 28:
        raise ValueError("Insufficient recent nonzero observations for a reliable replay.")
    origins = np.arange(len(y) - h, 55, -7)[::-1]
    truth = np.stack([y[i : i + h] for i in origins])
    predictions = np.stack([predict(y[:i], h, metric) for i in origins])
    errors = predictions - truth[:, None, :]
    mae = np.abs(errors).mean(axis=(0, 2))
    # Choose the model using only forecasts that had ended before the last four checks.
    selection = origins + h <= origins[-4]
    score = np.abs(errors[selection]).mean(axis=(0, 2))
    winner = int(np.argmin(score)) if model == "Auto" else MODELS.index(model)
    coverage = []
    for i, origin in enumerate(origins):
        previous = errors[origins + h <= origin]
        if len(previous) < 3:
            continue
        low, high = intervals(predictions[i], previous, metric)
        coverage.append(((low <= truth[i]) & (truth[i] <= high)).mean(axis=2))
    c = np.mean(coverage, axis=0)
    comparison = pd.DataFrame(
        dict(
            metric=metric,
            horizon=h,
            model=MODELS,
            origins=len(origins),
            selection_mae=score,
            final_four_mae=np.abs(errors[-4:]).mean(axis=(0, 2)),
            mae=mae,
            rmse=np.sqrt(np.mean(errors**2, axis=(0, 2))),
            wape_pct=100 * mae / truth.mean() if truth.mean() > 0 else np.nan,
            coverage80=100 * c[0],
            coverage95=100 * c[1],
            coverage_origins=len(coverage),
            selected=np.arange(len(MODELS)) == winner,
        )
    )
    point = predict(y, h, metric)
    low, high = intervals(point, errors, metric)
    result = pd.DataFrame(
        dict(
            date=pd.date_range(t.index[-1] + pd.Timedelta(days=1), periods=h),
            origin=t.index[-1],
            metric=metric,
            model=MODELS[winner],
            horizon=h,
            forecast=point[winner],
            low80=low[0, winner],
            high80=high[0, winner],
            low95=low[1, winner],
            high95=high[1, winner],
        )
    )
    return result, comparison
