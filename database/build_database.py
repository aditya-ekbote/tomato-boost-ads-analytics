"""Rebuild locally from data/raw. Publish only after all blocking checks pass."""

from pathlib import Path
import hashlib
import sys

ROOT = Path(__file__).resolve().parents[1]
if sys.prefix == sys.base_prefix:
    sys.path.insert(0, str(ROOT / ".deps"))
import duckdb
import pandas as pd

if __package__:
    from . import model_checks
else:
    import model_checks

DB = ROOT / "database"
RAW = ROOT / "data/raw"
KEYS = dict(
    restaurants="restaurant_id",
    campaigns="campaign_id",
    calendar="city,date",
    sessions="city,date,platform,app_version",
    ad_impressions="campaign_id,date",
    ad_clicks="click_id",
    orders="order_id",
)
TYPES = {}
for dtype, names in [
    ("DATE", "date start_date end_date onboarded_at"),
    ("TIMESTAMP", "order_ts click_ts"),
    ("BOOLEAN", "is_festival"),
    ("BIGINT", "impressions viewable_impressions sessions"),
    (
        "DECIMAL(18,2)",
        "rain_mm rating avg_item_price cpc_bid_inr daily_budget_inr cost_inr items_value_inr delivery_fee_inr discount_inr",
    ),
]:
    TYPES.update(dict.fromkeys(names.split(), dtype))


def grid(headers, rows):
    def line(row):
        return (
            "| " + " | ".join("NULL" if x is None else str(x).replace("|", "&#124;") for x in row) + " |"
        )

    return "\n".join([line(headers), line(["---"] * len(headers)), *map(line, rows)])


def build(con):
    sql = con.execute

    def one(q):
        return sql(q).fetchone()[0]

    checks, summaries, profiles, failures = [], [], [], []

    def check(label, query, review=False):
        n = one(query)
        checks.append([label, n, "Review" if review and n else "FAIL" if n else "Pass"])
        if n and not review:
            failures.append(f"{label} ({n})")

    if {f.stem for f in RAW.glob("*.csv")} != set(KEYS):
        raise ValueError("CSV inventory differs from the seven documented sources")
    sql("SET threads=4")
    sql("SET preserve_insertion_order=true")
    for schema in ["raw", "clean", "analysis"]:
        sql(f"CREATE SCHEMA {schema}")
    for t, key in KEYS.items():
        f = RAW / (t + ".csv")
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        source = ROOT / "datasets" / f.name
        if source.exists() and hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{f.name} differs from datasets export")
        sample = pd.read_csv(f, nrows=5, dtype=str, keep_default_na=False)
        cols = list(sample)
        if cols != (DB / "columns.txt").read_text().splitlines()[list(KEYS).index(t)].split():
            raise ValueError(f"Unexpected header in {t}")
        sql(
            f"CREATE TABLE raw.{t} AS FROM read_csv(?, header=true, all_varchar=true, parallel=false)",
            [str(f)],
        )
        n = one(f"SELECT count(*) FROM raw.{t}")
        exact = n - one(f"SELECT count(*) FROM (SELECT DISTINCT * FROM raw.{t})")
        repeated = one(
            f"SELECT count(*) FROM (SELECT {key} FROM raw.{t} GROUP BY ALL HAVING count(*)>1)"
        )
        summaries.append([f.name, n, len(cols), exact, repeated, key])
        expressions, fields = [], []
        for c in cols:
            dt = TYPES.get(c, "VARCHAR")
            expr = f"try_cast({c} AS {dt})"
            expressions.append(f"{expr} AS {c}")
            missing = one(f"SELECT count(*) FROM raw.{t} WHERE nullif(trim({c}),'') IS NULL")
            optional = (t, c) in [("orders", "customer_id"), ("calendar", "festival_name")]
            if missing and not optional:
                failures.append(f"{t}.{c} required ({missing})")
            pattern = {
                "DATE": r"\d{4}-\d{2}-\d{2}",
                "TIMESTAMP": r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}",
                "BIGINT": r"-?\d+",
                "BOOLEAN": "True|False",
                "DECIMAL(18,2)": r"-?\d+(\.\d{1,2})?",
            }.get(dt)
            pattern = dict(
                order_id="O[0-9]{7}",
                customer_id="U[0-9]{6}",
                restaurant_id="R[A-Z]{3}[0-9]{3}",
                campaign_id="CMP[0-9]{4}",
                click_id="K[0-9]{7}",
            ).get(c, pattern)
            invalid = 0
            if pattern:
                invalid = one(
                    f"SELECT count(*) FROM raw.{t} WHERE {c} IS NOT NULL AND ({expr} IS NULL OR NOT regexp_full_match({c},'{pattern}'))"
                )
                if invalid:
                    failures.append(f"{t}.{c} invalid ({invalid})")
            bounds = ""
            if dt not in ("VARCHAR", "BOOLEAN"):
                lo, hi = sql(f"SELECT min({expr}),max({expr}) FROM raw.{t}").fetchone()
                bounds = f"{lo} to {hi}"
            fields.append([c, dt, missing, invalid, bounds])
        profiles.extend(
            [
                f"### {f.name}",
                grid(["Column", "Clean type", "Missing", "Bad format", "Raw range"], fields),
                "First five source rows",
                grid(cols, sample.values),
                f"SHA-256 `{digest}`",
            ]
        )
        target = "TEMP TABLE typed_orders" if t == "orders" else f"TABLE clean.{t}"
        sql(f"CREATE {target} AS SELECT {','.join(expressions)} FROM raw.{t}")
        print(f.name, n, flush=True)
    if failures:
        raise ValueError(failures)
    sql((DB / "schema.sql").read_text())
    for t, key in {**KEYS, "cities": "city"}.items():
        nulls = " OR ".join(f"{c} IS NULL" for c in key.split(","))
        check(t + " missing key", f"SELECT count(*) FROM clean.{t} WHERE {nulls}")
        check(
            t + " duplicate key groups",
            f"SELECT count(*) FROM (SELECT {key} FROM clean.{t} GROUP BY ALL HAVING count(*)>1)",
        )
    if failures:
        raise ValueError(failures)
    sql((DB / "analysis.sql").read_text())
    model_checks.install(con)
    checks.extend(model_checks.audit(con))
    if failures:
        raise ValueError(failures)
    inventory = sql("""SELECT table_schema,table_name FROM information_schema.tables
                     WHERE table_schema IN ('clean','analysis','mart') ORDER BY ALL""").fetchall()
    counts = [[s + "." + t, one(f"SELECT count(*) FROM {s}.{t}")] for s, t in inventory]
    report = [
        "# Data quality report",
        (DB / "decisions.md").read_text(encoding="utf8"),
        "## Raw inventory",
        f"{sum(r[1] for r in summaries):,} source rows. Exact repeats count excess rows. Repeated keys count groups.",
        grid(["CSV", "Rows", "Columns", "Exact repeats", "Repeated keys", "Key"], summaries),
        "## Published tables",
        grid(["Table", "Rows"], counts),
        "## Automated checks",
        "Counts are exceptions. Review rows are retained. Other exceptions stop publication.",
        grid(["Test", "Count", "Result"], checks),
        "## Source profiles",
        "Raw fields are VARCHAR with empty fields read as NULL. Blank sample cells are empty in the CSV. All fields are required except orders.customer_id and calendar.festival_name. Bad format checks cover IDs and typed fields.",
        *profiles,
    ]
    return "\n\n".join(report) + "\n"


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory(dir=DB) as tmp:
        path = Path(tmp) / "tomato.duckdb"
        with duckdb.connect(str(path)) as con:
            report = build(con)
        # Replace the working database only after the new copy passes every required check.
        path.replace(DB / path.name)
        (DB / "data_quality_report.md").write_text(report, encoding="utf8")
    print("Blocking checks passed. See database/data_quality_report.md for review items.")
