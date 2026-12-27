WITH weeks AS (
    SELECT date_trunc('week', date)::DATE AS monday, sum(delivered_items_inr) AS gmv_inr
    FROM analysis.orders_city_day WHERE city = 'Kolkata' GROUP BY 1
), comparisons AS (
    SELECT *, lag(gmv_inr) OVER (ORDER BY monday) AS prior_inr FROM weeks
)
SELECT monday, monday - 7 AS prior_monday, prior_inr, gmv_inr,
       gmv_inr - prior_inr AS change_inr,
       100.0 * (gmv_inr - prior_inr) / nullif(prior_inr, 0) AS change_pct
FROM comparisons ORDER BY gmv_inr, monday;
