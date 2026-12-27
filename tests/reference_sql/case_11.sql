SELECT NULL AS label, count(*) AS amount FROM clean.orders WHERE status='cancelled' and city='Chennai';
