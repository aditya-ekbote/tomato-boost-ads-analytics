SELECT NULL AS label, count(*) filter(status='delivered') AS amount FROM clean.orders WHERE order_ts::date='2026-07-04';
