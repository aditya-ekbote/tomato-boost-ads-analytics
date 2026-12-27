"""Test the current snapshot, or install views transactionally with --install."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
KEYS = {
    "dim_city": ("city", "clean.cities"),
    "dim_restaurant": ("restaurant_id", "clean.restaurants"),
    "dim_campaign": ("campaign_id", "clean.campaigns"),
    "dim_city_day": ("city,date", "clean.calendar"),
    "dim_date": ("date", None),
    "fct_order": ("order_id", "clean.orders"),
    "fct_click": ("click_id", "clean.ad_clicks"),
    "fct_impression": ("campaign_id,date", "clean.ad_impressions"),
    "fct_session": ("city,date,platform,app_version", "clean.sessions"),
    "bridge_credit": ("order_id", None),
    "fct_campaign_day": ("campaign_id,date", "analysis.campaign_day"),
}


def install(db):
    for path in sorted((HERE / "models").glob("*.sql")):
        db.execute(path.read_text(encoding="utf8"))


def audit(db):
    results = []

    def check(name, query, warning=False):
        value = db.execute(query).fetchone()[0]
        status = "Pass" if value == 0 else "Review" if warning else "FAIL"
        results.append([name, value, status])

    db.execute("SET search_path='clean,analysis,raw'")
    for line in (HERE / "checks.txt").read_text(encoding="utf8").splitlines():
        if line.strip():
            name, q = line.split("|", 1)
            check(name.lstrip("?"), q, name.startswith("?"))

    baseline = json.loads((HERE / "tests/snapshot.json").read_text())
    for table, n in list(baseline.items()):
        if table.startswith("raw."):
            baseline.setdefault(table.replace("raw.", "clean."), n)
    for table, n in baseline.items():
        check(table + " count drift", f"SELECT abs(count(*)-{n}) FROM {table}")
        if table.startswith(("clean.", "raw.")):
            cols = db.execute("DESCRIBE " + table).fetchall()
            fields = [
                f"nullif(trim({c}::varchar),'') IS NULL" if typ == "VARCHAR" else f"{c} IS NULL"
                for c, typ, *_ in cols
                if (table.split(".")[1], c)
                not in [("orders", "customer_id"), ("calendar", "festival_name")]
            ]
            check(
                table + " missing required fields",
                "SELECT count(*) FROM " + table + " WHERE " + " OR ".join(fields),
            )

    for view, (keys, parent) in KEYS.items():
        table = "mart." + view
        nulls = " OR ".join(k + " IS NULL" for k in keys.split(","))
        check(table + " null key", f"SELECT count(*) FROM {table} WHERE {nulls}")
        check(table + " duplicate keys", f"SELECT count(*)-count(distinct ({keys})) FROM {table}")
        if parent:
            check(
                table + " grain mismatch",
                f"SELECT abs(count(*)-(SELECT count(*) FROM {parent})) FROM {table}",
            )
        if view.startswith("fct_"):
            check(
                table + " city-day FK",
                f"SELECT count(*) FROM {table} ANTI JOIN mart.dim_city_day USING(city,date)",
            )
    check(
        "City-day date FK", "SELECT count(*) FROM mart.dim_city_day ANTI JOIN mart.dim_date USING(date)"
    )
    check(
        "Raw repeated order rows beyond first copy",
        "SELECT count(*)-count(distinct order_id) FROM raw.orders",
        True,
    )
    for block in (HERE / "tests/reconcile.sql").read_text().split("-- test: ")[1:]:
        label, q = block.strip().split("\n", 1)
        check(label, "SELECT count(*) FROM (" + q.rstrip(";") + ")")
    # Check that the app and the database credit the same click for each order.
    ref = (HERE.parent / "sql/questions/q06_sales_roas.sql").read_text().split(", totals AS")[0]
    check(
        "Q6 credit pairs differ",
        ref
        + """
        SELECT count(*) FROM credited q FULL JOIN mart.bridge_credit b USING(order_id,click_id)
        WHERE q.order_id IS NULL OR b.order_id IS NULL""",
    )
    failures = [x for x in results if x[-1] == "FAIL"]
    if failures:
        raise ValueError(failures)
    return results


if __name__ == "__main__":
    if sys.prefix == sys.base_prefix:
        sys.path.insert(0, str(HERE.parent / ".deps"))
    import duckdb

    update = "--install" in sys.argv
    with duckdb.connect(str(HERE / "tomato.duckdb"), read_only=not update) as db:
        db.execute("SET threads=4")
        db.execute("BEGIN")
        if update:
            install(db)
        results = audit(db)
        db.execute("COMMIT")
    for name, n, status in results:
        if n:
            print(status, name, n)
    print(len(results), "checks,", sum(x[-1] == "Review" for x in results), "reviews, 0 failures")
