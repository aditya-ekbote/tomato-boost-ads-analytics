SELECT city AS label, 100.0*count(*) filter(status='cancelled')/count(*) AS amount FROM clean.orders WHERE true GROUP BY 1 ORDER BY 2 asc,1 LIMIT 1;
