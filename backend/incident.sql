WITH comparison AS (
    SELECT city, sum(IF(date<'2026-08-24',-delivered_items_inr,delivered_items_inr)) AS delta,
           sum(payment_failed) FILTER (WHERE date<'2026-08-24') AS before_fail,
           sum(payment_failed) FILTER (WHERE date>='2026-08-24') AS after_fail
    FROM analysis.orders_city_day WHERE date BETWEEN '2026-08-17' AND '2026-08-30'
    GROUP BY city
), versions AS (
    SELECT city,app_version,count(*) AS attempts,count(*) FILTER (WHERE status='payment_failed') AS failures
    FROM clean.orders WHERE order_ts::DATE BETWEEN '2026-08-24' AND '2026-08-30'
    AND platform='android' AND payment_method='UPI' GROUP BY city,app_version
)
SELECT *, (SELECT sum(delta) FROM comparison) AS national
FROM comparison JOIN versions USING(city)
WHERE city='Kolkata' ORDER BY failures DESC
