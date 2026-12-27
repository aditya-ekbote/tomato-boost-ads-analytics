SELECT NULL AS label, count(*) AS amount FROM clean.orders WHERE payment_method='card' and order_ts::date='2026-08-27' and status='payment_failed';
