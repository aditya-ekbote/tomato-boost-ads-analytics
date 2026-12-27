"""Only compiled analytical SELECTs are accepted. This is not a general SQL console."""

import re

import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

FUNCTIONS = set(
    "SUM CAST COUNT MAX CASE LAG ROW_NUMBER IF COALESCE RANK NULLIF OR AND DATE_TRUNC TIMESTAMP_TRUNC AVG MIN CEIL".split()
)
COLUMNS = {
    "clean.orders": "order_id customer_id restaurant_id order_ts items_value_inr city platform app_version payment_method status",
    "clean.restaurants": "name city restaurant_id cuisine",
    "clean.ad_clicks": "click_id click_ts customer_id restaurant_id campaign_id platform cost_inr",
    "clean.cities": "city launch_date",
    "clean.campaigns": "campaign_id start_date",
    "analysis.campaign_day": "city campaign_id date restaurant_id impressions clicks spend_inr",
    "analysis.orders_city_day": "city date delivered delivered_items_inr payment_failed",
}
# Allow only table joins used by the approved queries.
EDGES = {
    ("clean.orders", "clean.ad_clicks"): "restaurant_id customer_id",
    ("clean.ad_clicks", "per_click"): "click_id",
    ("credited", "clean.ad_clicks"): "click_id",
    ("clean.ad_clicks", "clean.restaurants"): "restaurant_id",
    ("clean.restaurants", "clean.cities"): "city",
    ("analysis.campaign_day", "clean.campaigns"): "campaign_id",
    ("clean.orders", "periods"): "restaurant_id",
    ("analysis.orders_city_day", "clean.cities"): "city",
    ("analysis.campaign_day", "clean.cities"): "city",
    ("comparison", "versions"): "city",
    ("windows", "analysis.orders_city_day"): "date BETWEEN week20 AND week20 + 13",
    **{
        (src, "clean.restaurants"): "r.restaurant_id = f.restaurant_id"
        for src in ("clean.orders", "analysis.campaign_day", "click_credit")
    },
}


def check_scope(scope):
    tables = {}
    physical = {}
    for alias, (node, source) in scope.selected_sources.items():
        if isinstance(source, exp.Table):
            table = f"{source.db}.{source.name}".lower()
            if table not in COLUMNS:
                raise ValueError("Unapproved table")
            physical[alias] = set(COLUMNS[table].split())
            tables[alias] = table
        else:
            tables[alias] = node.name
    if physical:
        permitted = set().union(*physical.values())
        # These extra columns come from the launch and weekly comparisons.
        if "credited" in tables.values():
            permitted.add("items_value_inr")
        if "periods" in tables.values():
            permitted.update(("basis", "differs", "launch_day"))
        if "windows" in tables.values():
            permitted.update(("basis", "week20"))
        for col in scope.columns:
            if col.table and col.table not in physical and col.table in tables:
                continue
            if col.name not in physical.get(col.table, permitted):
                raise ValueError("Unapproved column")
        for projection in scope.expression.selects:
            if projection.is_star:
                raise ValueError("Explicit columns required")
    seen = []
    if tables:
        seen.append(next(iter(tables.values())))
    for join in scope.expression.args.get("joins", []):
        target = tables[join.this.alias_or_name]
        on = join.args.get("on")
        condition = on.sql() if on is not None else " ".join(x.name for x in join.args.get("using", []))
        if not condition or not any(EDGES.get((src, target)) == condition for src in seen):
            raise ValueError("Unapproved join")
        seen.append(target)
    return len(physical)


def validate(sql):
    if len(sql) > 16000 or re.search(
        r";|/\*|\$|\\|\b(recursive|pragma|attach|detach|copy|install|load|call|into|pivot_wider)\b",
        sql,
        re.I,
    ):
        raise ValueError("Restricted SQL")
    statements = sqlglot.parse(sql, read="duckdb")
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise ValueError("Only one SELECT is permitted")
    tree = statements[0]
    if any(isinstance(n, (exp.DDL, exp.DML, exp.Command, exp.Into, exp.Unnest)) for n in tree.walk()):
        raise ValueError("Unsupported operation")
    for func in tree.find_all(exp.Func):
        if func.sql_name() not in FUNCTIONS:
            raise ValueError("Unknown function")
        if isinstance(func.parent, exp.Dot):
            raise ValueError("Qualified function")
    if any(not isinstance(t.this, exp.Identifier) or t.catalog for t in tree.find_all(exp.Table)):
        raise ValueError("Only project tables are available")
    if not sum(check_scope(scope) for scope in traverse_scope(tree)):
        raise ValueError("Missing analytical source")
