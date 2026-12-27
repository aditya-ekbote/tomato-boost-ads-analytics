"""Run from the project root with python -m scripts.verify_readout."""
import csv
from math import isclose
from pathlib import Path
import tempfile
import duckdb
from database.build_database import build, DB
from backend.database import PATH


def verify():
    folder=DB.parent/"analysis/results"
    def read(name):
        with (folder/(name+".csv")).open(encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle))
    estimates={row["measure"]:float(row["estimate"]) for row in read("incrementality_results")}
    compare={row["city"]:row for row in read("week21_results")}
    with tempfile.TemporaryDirectory() as tmp,duckdb.connect(str(PATH),read_only=True) as db:
        with duckdb.connect(str(Path(tmp)/"check.duckdb")) as fresh:
            report=build(fresh)
            assert "1,656,881 source rows" in report
            for statement in [
                "select count(*),sum(items_value_inr) from clean.orders where status='delivered'",
                "select count(*),sum(cost_inr) from clean.ad_clicks",
                "select sum(impressions) from clean.ad_impressions",
                "select count(*) from mart.bridge_credit"]:
                actual=db.execute(statement).fetchone()
                assert actual==fresh.execute(statement).fetchone()
                print(statement,actual)
        # Compute city aggregates directly at order grain, with an explicit pre/post gap.
        change=db.execute("""WITH by_city AS (
            SELECT city,launch_date, sum(sign_) n,sum(sign_*items_value_inr) g
            FROM (SELECT city,items_value_inr,if(order_ts::date<'2026-06-01',-1,1) sign_
            FROM clean.orders WHERE status='delivered' AND
            (order_ts::date BETWEEN '2026-04-06' AND '2026-05-24'
            OR order_ts::date BETWEEN '2026-06-01' AND '2026-07-19'))
            JOIN clean.cities USING(city) GROUP BY ALL)
            SELECT sum(if(launch_date='2026-06-01',n,-0.8*n)),
            sum(if(launch_date='2026-06-01',g,-0.8*g)) FROM by_city""").fetchone()
        spend=db.execute("""SELECT sum(cost_inr) FROM clean.ad_clicks JOIN clean.restaurants USING(restaurant_id)
            JOIN clean.cities USING(city) WHERE launch_date='2026-06-01'
            AND click_ts::DATE BETWEEN '2026-06-01' AND '2026-07-19'""").fetchone()[0]
        credited=db.execute("""SELECT sum(items_value_inr) FROM mart.bridge_credit b
            JOIN clean.orders o ON b.order_id=o.order_id JOIN clean.ad_clicks c ON b.click_id=c.click_id
            JOIN clean.cities l ON o.city=l.city WHERE l.launch_date='2026-06-01'
            AND c.click_ts::date BETWEEN '2026-06-01' AND '2026-07-19'""").fetchone()[0]
        for key,val in zip(["additional_orders","additional_gmv_inr","spend_inr","matched_attributed_gmv",
                            "incremental_roas","matched_attributed_roas"],[*change,spend,credited,change[1]/spend,credited/spend]):
            assert isclose(float(val),estimates[key],abs_tol=1e-7)
            print(key,round(val,6))
        for city,total in db.execute("""SELECT coalesce(city,'India'),
                sum(items_value_inr*if(order_ts::date<'2026-08-24',-1,1))
                FROM clean.orders WHERE status='delivered' AND order_ts::DATE BETWEEN '2026-08-17' AND '2026-08-30'
                GROUP BY GROUPING SETS ((city),())""").fetchall():
            assert float(total)==float(compare[city]["change_inr"])
        incident=db.execute("""SELECT count(*),count(*) FILTER(status='payment_failed')
            FROM clean.orders WHERE city='Kolkata' AND order_ts::date BETWEEN '2026-08-24' AND '2026-08-29'
            AND platform='android' AND payment_method='UPI' AND app_version='7.4.0'""").fetchone()
        assert incident==(940,606)
        print("All nine cities, India, and incident totals verified.")


if __name__=="__main__":
    verify()

