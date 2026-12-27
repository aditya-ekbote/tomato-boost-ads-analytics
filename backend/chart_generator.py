"""Generate chart specifications from the same bounded rows as the answer."""

import csv
from dataclasses import asdict, replace

from . import agent, database
from .query_planner import METRICS


def spec(kind, title, points, unit=""):
    return dict(kind=kind, title=title, points=points, unit=unit)


def template(key, rows, result):
    row = rows[0]
    if key == "impact":
        with (database.ROOT / "analysis/results/incrementality_results.csv").open(
            encoding="utf-8-sig"
        ) as f:
            estimates = {r["measure"]: r for r in csv.DictReader(f)}
        name, field, unit = ("incremental_roas", "iroas", "×")
        if "proxy" not in row and "roas" not in result["interpreted"]:
            name, field, unit = (
                ("additional_gmv_inr", "extra", "₹")
                if result["value"] == row["extra"]
                else ("additional_orders", "lift", "")
            )
        ci = estimates[name]
        point = dict(label=name.replace("_", " "), value=row[field])
        if abs(float(ci["estimate"]) - float(row[field])) < 0.001:
            point.update(low=float(ci["low95"]), high=float(ci["high95"]))
            result["notes"].append(
                "95% interval from the Day 3 rollout analysis. Different pre-trends limit causal interpretation."
            )
        points = [point]
        if "proxy" in row:
            points.insert(0, dict(label="Matched sales proxy", value=row["proxy"]))
        return spec("interval", "Early-city rollout estimates", points, unit)
    if key == "incident":
        sql, days = database.run("""SELECT date, payment_failed FROM analysis.orders_city_day
            WHERE city='Kolkata' AND date BETWEEN '2026-08-17' AND '2026-08-30' ORDER BY date""")
        result.update(supporting_sql=sql, supporting_rows=days)
        return spec(
            "line",
            "Kolkata · daily payment failures",
            [dict(label=d["date"], value=d["payment_failed"]) for d in days],
        )
    if key == "11":
        return spec(
            "composition",
            "Share of attempts",
            [dict(label=r["status"], value=r["share_pct"]) for r in rows],
            "%",
        )
    if key == "13":
        return spec(
            "composition",
            "Spend concentration",
            [
                dict(label="Top decile", value=row["share_pct"]),
                dict(label="Remaining", value=100 - row["share_pct"]),
            ],
            "%",
        )
    if key in ("9", "10", "14"):
        a, b = {
            "9": ("before_inr", "after_inr"),
            "10": ("prior_inr", "gmv_inr"),
            "14": ("prior_inr", "current_inr"),
        }[key]
        return spec(
            "grouped",
            "AOV" if key == "9" else "Weekly GMV",
            [
                dict(label=r.get("basis", "Kolkata"), series=k.replace("_inr", ""), value=r[k])
                for r in rows
                for k in [a, b]
            ],
            "₹",
        )


def analyze(question):
    context = {}
    result = agent.ask(question, context)
    result.update(context, charts=[], notes=[])
    if not result["sql"]:
        return result
    plan = context["plan"]
    rows = context["rows"]
    if isinstance(plan, dict):
        result["charts"] = [template(plan["template"], rows, result)]
    else:
        result["plan"] = asdict(plan)
        for i, key in enumerate(plan.metrics):
            metric = METRICS[key]
            result["notes"].append(metric["name"] + " · " + metric["limitations"])
            points = []
            time = next((j for j, k in enumerate(plan.groups) if k in ("day", "week", "month")), None)
            for r in rows:
                value = r[f"amount{i}"]
                dims = [str(r[f"dim{j}"]) for j in range(len(plan.groups))]
                if "period_no" in r:
                    label = " to ".join(map(str, plan.periods[r["period_no"] - 1]))
                elif time is not None:
                    label = dims.pop(time)
                else:
                    label = " / ".join(dims) or "Selected period"
                points.append(
                    dict(label=label, series=" / ".join(dims) if time is not None else "", value=value)
                )
            kind = (
                "kpi"
                if len(points) == 1
                else "grouped"
                if len(plan.periods) == 2
                else "ranking"
                if plan.ranked
                else "line"
                if time is not None
                else "bar"
            )
            if any(p["value"] is not None for p in points):
                result["charts"].append(
                    spec(
                        kind,
                        metric["name"],
                        points,
                        dict(money="₹", pct="%", ratio="×", count="")[metric["unit"]],
                    )
                )
        # For a single total, show how it changed over time when possible.
        if len(plan.metrics) == 1 and not plan.groups and len(plan.periods) == 1 and result["charts"]:
            start, end = plan.periods[0]
            grain = "day" if (end - start).days < 20 else "week" if (end - start).days < 120 else "month"
            if end > start and metric["source"] != "credit":
                trend = replace(plan, groups=[grain], limit=20)
                try:
                    sql, daily = database.run(agent.compile_query(trend))
                    if len(daily) > 1:
                        result.update(supporting_sql=sql, supporting_rows=daily)
                        result["trend"] = spec(
                            "line",
                            metric["name"] + " by " + grain,
                            [dict(label=r["dim0"], value=r["amount0"]) for r in daily],
                            result["charts"][0]["unit"],
                        )
                except Exception:
                    result["notes"].append(
                        "Supporting trend unavailable. The main aggregate is unaffected."
                    )
    if not result["charts"]:
        result["notes"].append("There is no defined value to plot for this selection.")
    return result
