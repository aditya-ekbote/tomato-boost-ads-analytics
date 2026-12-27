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
), per_click AS (
    -- Preserve clicks with zero orders and avoid multiplying the denominator.
    SELECT click_id, count(*) AS orders FROM credited GROUP BY click_id
)
SELECT r.cuisine, count(*) AS clicks, sum(coalesce(p.orders, 0)) AS attributed_orders,
       100.0 * sum(coalesce(p.orders, 0)) / nullif(count(*), 0) AS conversion_pct,
       count(DISTINCT c.restaurant_id) AS restaurants
FROM clean.ad_clicks c
JOIN clean.restaurants r USING (restaurant_id)
LEFT JOIN per_click p USING (click_id)
GROUP BY r.cuisine ORDER BY conversion_pct DESC, r.cuisine;
