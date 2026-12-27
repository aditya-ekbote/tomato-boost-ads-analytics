SELECT NULL AS label, count(*) filter(status='delivered') AS amount FROM clean.orders WHERE true;
