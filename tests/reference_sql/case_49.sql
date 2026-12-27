SELECT platform AS label, 100.0*count(*) filter(status='cancelled')/count(*) AS amount FROM clean.orders WHERE payment_method='wallet' GROUP BY 1 ORDER BY 2 desc nulls last,1 LIMIT 20;
