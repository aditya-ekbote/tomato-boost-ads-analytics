"""All expressions and joins originate here or in the trusted local metric registry."""

from .query_planner import ALLOWED, DIMS, METRICS, MODEL, ROOT, Clarify


def credit_sql():
    # Group orders by click first so a click that led to two orders is charged only once.
    path = ROOT / MODEL["sources"]["credit"]["attribution"]
    return (
        path.read_text(encoding="utf8").split(", totals AS")[0]
        + """, per_click AS (
    SELECT click_id,count(*) AS credited,sum(items_value_inr) AS revenue
    FROM credited GROUP BY click_id
), click_credit AS (
    SELECT c.click_id,c.click_ts,c.customer_id,c.restaurant_id,c.campaign_id,c.platform,c.cost_inr,coalesce(p.credited,0) AS credited,coalesce(p.revenue,0) AS revenue
    FROM clean.ad_clicks c LEFT JOIN per_click p USING(click_id)
)
"""
    )


def compile_query(plan):
    metrics = plan.metrics
    sources = {METRICS[k]["source"] for k in metrics}
    dims = set(plan.groups) | set(plan.filters)
    if sources == {"ads", "credit"} or ("platform" in dims and sources == {"ads"}):
        if set(metrics) & {"ctr", "impressions", "advertisers"}:
            raise Clarify(
                "This combination needs impression data at a different grain. Choose a separate breakdown."
            )
        sources = {"credit"}
    if len(sources) != 1 or "impact" in sources:
        raise Clarify(
            "These metrics use different grains. Ask separately for order and advertising measures."
        )
    source = sources.pop()
    if not dims <= set(ALLOWED[source]):
        raise Clarify("That filter or breakdown is unavailable for the requested metric.")
    if "status" in dims and set(metrics) != {"attempts"}:
        raise Clarify("Status breakdowns use all order attempts. Ask for order attempts by status.")
    src = MODEL["sources"][source]
    dt = "f." + src["date"] + "::DATE"

    def window(pair):
        a, b = pair
        return f"{dt} BETWEEN DATE '{a}' AND DATE '{b}'"

    predicates = ["(" + " OR ".join(map(window, plan.periods)) + ")"]
    for k, vals in plan.filters.items():
        values = ",".join("'" + x.replace("'", "''") + "'" for x in vals)
        predicates.append(f"{DIMS[k]} IN ({values})")
    fields = []
    if len(plan.periods) == 2:
        if plan.groups:
            raise Clarify("Compare two periods for one selection, or ask for a grouped trend.")
        fields.append(f"CASE WHEN {window(plan.periods[0])} THEN 1 ELSE 2 END AS period_no")
    for i, k in enumerate(plan.groups):
        expr = f"date_trunc('{k}',{dt})::DATE" if k in ("week", "month", "day") else DIMS[k]
        fields.append(f"{expr} AS dim{i}")
    count = len(fields)
    for i, k in enumerate(metrics):
        spec = METRICS[k]
        calc = spec["calculation"]
        if source == "credit" and k in ("spend", "clicks"):
            calc = MODEL["click_calculations"][k]
        if spec["filters"] == "delivered":
            calc = calc.replace(
                "sum(f.items_value_inr)", "sum(IF(f.status='delivered',f.items_value_inr,0))"
            )
            if k != "gmv":
                calc += " FILTER (WHERE " + MODEL["filters"]["delivered"] + ")"
        elif spec["filters"] == "active":
            calc += " FILTER (WHERE " + MODEL["filters"]["active"] + ")"
        fields.append(f"{calc} AS amount{i}")
    if "restaurant" in plan.groups:
        fields.append("min(r.city) AS location")
    tail = ""
    if count:
        indexes = ",".join(str(i + 1) for i in range(count))
        priority = ""
        if plan.ranked or (len(plan.periods) == 1 and not set(plan.groups) & {"week", "month", "day"}):
            priority = "amount0 " + ("ASC" if plan.direction == "asc" else "DESC") + " NULLS LAST, "
        tail = f" GROUP BY {indexes} ORDER BY {priority}{indexes} LIMIT {int(plan.limit)}"
    prefix = credit_sql() if source == "credit" else ""
    return (
        prefix + "SELECT " + ", ".join(fields) + f" FROM {src['table']} f "
        "JOIN clean.restaurants r ON r.restaurant_id=f.restaurant_id WHERE "
        + " AND ".join(predicates)
        + tail
    )


def fmt(k, v):
    if v is None:
        return "unavailable"
    return {"money": f"₹{v:,.2f}", "pct": f"{v:.4f}%", "count": f"{v:,.0f}", "ratio": f"{v:.4f}×"}[
        METRICS[k]["unit"]
    ]


def summarize(plan, rows):
    metrics = plan.metrics
    scope = ", ".join(f"{a} to {b}" for a, b in plan.periods)
    scope += "".join(", " + ", ".join(vals) for vals in plan.filters.values())
    if not rows or all(r["amount0"] is None for r in rows) and len(metrics) == 1:
        return f"No matching data or undefined denominator for {scope}.", None

    def label(r):
        return " / ".join(str(r[f"dim{i}"]) for i in range(len(plan.groups)))

    def values(r):
        return ", ".join(
            METRICS[k]["name"] + " " + fmt(k, r[f"amount{i}"]) for i, k in enumerate(metrics)
        )

    notes = []
    if any(METRICS[k]["source"] == "credit" for k in metrics):
        notes.append("Provisional 24-hour last-click attribution by click date.")
    if "roas" in metrics:
        notes.append(METRICS["roas"]["limitations"])
    value = None
    if len(plan.periods) == 2:
        if len(rows) != 2:
            return f"One period has no matching observations for {scope}.", None
        changes = []
        for i, k in enumerate(metrics):
            a, b = [r[f"amount{i}"] for r in rows]
            if a is None or b is None:
                continue
            delta = b - a
            pct = f"{100 * delta / a:+.4f}%" if a else "undefined change from zero"
            unit = " percentage points" if METRICS[k]["unit"] == "pct" else ""
            change = f"{delta:+.4f}" + unit if unit else fmt(k, delta)
            changes.append(f"{METRICS[k]['name']} {fmt(k, a)} → {fmt(k, b)} ({change}, {pct})")
            if len(metrics) == 1:
                value = float(delta)
        text = " | ".join(changes) or "Undefined comparison."
    else:
        text = " | ".join(
            (label(r) + " " if plan.groups else "")
            + (r["location"] + " " if "location" in r else "")
            + values(r)
            for r in rows
        )
        if len(rows) == 1:
            v = rows[0]["amount0"]
            if plan.groups and plan.ranked:
                value = label(rows[0])
            elif len(metrics) == 1 and v is not None:
                value = int(v) if METRICS[metrics[0]]["unit"] == "count" else float(v)
        if len(rows) == 20:
            notes.append("Showing up to 20 rows.")
    return f"{scope} — {text}. " + " ".join(notes), value
