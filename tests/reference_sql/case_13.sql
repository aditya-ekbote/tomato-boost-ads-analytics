WITH pairs AS (
        SELECT city, launch_date, sum(IF(order_ts::DATE<'2026-06-01',-1,1)*items_value_inr) delta
        FROM clean.orders JOIN clean.cities USING(city)
        WHERE status='delivered' AND (order_ts::date BETWEEN '2026-04-06' AND '2026-05-24'
        OR order_ts::date BETWEEN '2026-06-01' AND '2026-07-19') GROUP BY ALL)
        SELECT NULL, sum(IF(launch_date='2026-06-01',delta,-0.8*delta)) FROM pairs;
