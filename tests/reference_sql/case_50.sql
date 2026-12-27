SELECT month(order_ts) AS label, count(*) filter(status='delivered') AS amount FROM clean.orders WHERE month(order_ts) in (4,9) GROUP BY 1 ORDER BY 1 LIMIT 20;
