SELECT NULL AS label, sum(items_value_inr) filter(status='delivered') AS amount FROM clean.orders WHERE city in ('Hyderabad','Bengaluru');
