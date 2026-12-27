-- Day 1 working GMV, excluding fees, cancellations and payment failures.
SELECT count(*) AS delivered, sum(items_value_inr) AS gmv_inr
FROM clean.orders
WHERE status = 'delivered';
