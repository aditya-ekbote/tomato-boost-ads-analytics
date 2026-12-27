SELECT NULL AS label, avg(items_value_inr) filter(status='delivered') AS amount FROM clean.orders WHERE restaurant_id='RBEN001' and month(order_ts)=9;
