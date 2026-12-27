SELECT city AS label, sum(items_value_inr) filter(status='delivered') AS amount FROM clean.orders WHERE city in ('Delhi','Jaipur') GROUP BY 1 ORDER BY 2 desc nulls last,1 LIMIT 20;
