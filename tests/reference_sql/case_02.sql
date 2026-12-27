SELECT NULL AS label, count(*) AS amount FROM clean.orders WHERE order_ts::date='2026-08-15' and city='Delhi';
