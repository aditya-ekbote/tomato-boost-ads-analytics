SELECT NULL AS label, 100.0*count(*) filter(status='payment_failed')/count(*) AS amount FROM clean.orders WHERE true;
