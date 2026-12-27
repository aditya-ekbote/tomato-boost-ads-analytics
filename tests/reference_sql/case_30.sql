SELECT month(order_ts) AS label, sum(items_value_inr) filter(status='delivered') AS amount FROM clean.orders WHERE month(order_ts) in (7,8) GROUP BY 1 ORDER BY 1 LIMIT 20;
