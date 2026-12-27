SELECT date_trunc('week',order_ts)::date AS label, count(*) filter(status='delivered') AS amount FROM clean.orders WHERE city='Pune' and month(order_ts)=7 GROUP BY 1 ORDER BY 1 LIMIT 20;
