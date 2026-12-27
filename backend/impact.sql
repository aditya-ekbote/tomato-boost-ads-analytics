-- Day 3 citywide difference in differences. Seven weeks per window.
WITH changes AS (
    SELECT city, launch_date = DATE '2026-06-01' AS early,
           sum(IF(date < '2026-06-01', -delivered, delivered)) AS orders_delta,
           sum(IF(date < '2026-06-01', -delivered_items_inr, delivered_items_inr)) AS gmv_delta
    FROM analysis.orders_city_day JOIN clean.cities USING(city)
    WHERE date BETWEEN '2026-04-06' AND '2026-05-24'
       OR date BETWEEN '2026-06-01' AND '2026-07-19'
    GROUP BY city, launch_date
), effects AS (
    SELECT 4*(avg(orders_delta) FILTER (WHERE early)-avg(orders_delta) FILTER (WHERE NOT early)) AS lift,
           4*(avg(gmv_delta) FILTER (WHERE early)-avg(gmv_delta) FILTER (WHERE NOT early)) AS extra,
           (SELECT sum(spend_inr) FROM analysis.campaign_day JOIN clean.cities USING(city)
            WHERE launch_date='2026-06-01' AND date BETWEEN '2026-06-01' AND '2026-07-19') AS spend
    FROM changes
)
SELECT *,extra/nullif(spend,0) AS iroas FROM effects
