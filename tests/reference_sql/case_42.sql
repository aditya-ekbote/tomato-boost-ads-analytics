SELECT platform AS label, count(*) filter(status='delivered') AS amount FROM clean.orders WHERE month(order_ts)=8 GROUP BY 1 ORDER BY 2 desc nulls last,1 LIMIT 3;
