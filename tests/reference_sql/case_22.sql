SELECT payment_method AS label, count(*) AS amount FROM clean.orders WHERE city='Delhi' GROUP BY 1 ORDER BY 2 desc nulls last,1 LIMIT 20;
