-- Provisional 24h last click. Tied latest clicks receive no credit.
WITH candidates AS (
    SELECT o.order_id, o.customer_id, o.items_value_inr, c.click_id,
           rank() OVER (PARTITION BY o.order_id ORDER BY c.click_ts DESC) AS recency,
           count(*) OVER (PARTITION BY o.order_id, c.click_ts) AS simultaneous
    FROM clean.orders o
    JOIN clean.ad_clicks c USING (restaurant_id, customer_id)
    WHERE o.status = 'delivered'
      AND c.click_ts < o.order_ts
      AND c.click_ts >= o.order_ts - INTERVAL '24 hours'
), credited AS (
    SELECT * FROM candidates WHERE recency = 1 AND simultaneous = 1
), totals AS (
    -- Proxy only. Retain spend from all clicks, even those without an order.
    SELECT sum(items_value_inr) AS attributed_inr,
           (SELECT sum(cost_inr) FROM clean.ad_clicks) AS spend_inr
    FROM credited
)
SELECT *, attributed_inr / nullif(spend_inr, 0) AS attributed_roas FROM totals;
