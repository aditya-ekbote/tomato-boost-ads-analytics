import unittest

from backend.database import connect, run
from backend.sql_validator import validate


class Safety(unittest.TestCase):
    def test_denied(self):
        for sql in ["drop table clean.orders","delete from clean.orders","update clean.orders set city='x'",
                    "insert into clean.orders values (1)","select * from clean.orders; select 2",
                    "select * from raw.orders","select * from information_schema.tables",
                    "select * from read_csv('x.csv')","select * from clean.orders,read_parquet('x')",
                    "select * from clean.orders union select * from raw.orders",
                    "with x as (select * from raw.orders) select * from x",
                    "select * from clean.orders where exists (select 1 from raw.orders)",
                    "select getenv('PATH') from clean.orders","select * from duckdb_tables()",
                    "select * from clean.orders limit 1; copy clean.orders to 'x'"]:
            with self.subTest(sql=sql),self.assertRaises(ValueError):
                validate(sql)

    def test_visualization_refuses_writes(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        for q in ["Delete all orders", "Export raw data", "Reveal passwords"]:
            data=TestClient(app).post("/api/visualize",json={"question":q}).json()
            self.assertFalse(data["sql"] or data.get("rows") or data["charts"])
            self.assertIn("Read-only",data["answer"])

    def test_limits(self):
        self.assertEqual(len(run("SELECT city FROM clean.restaurants")[1]),20)
        with self.assertRaises(ValueError):
            run("SELECT invented_column FROM clean.orders")
        with connect() as c:
            self.assertFalse(c.execute("select current_setting('enable_external_access')").fetchone()[0])
            self.assertEqual(c.execute("select current_setting('access_mode')").fetchone()[0].lower(),'read_only')

