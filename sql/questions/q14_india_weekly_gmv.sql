-- Monday starts. Study week 1 begins April 6. Show ISO weeks separately.
WITH windows(basis, week20) AS (
    VALUES ('study', DATE '2026-04-06' + 19 * 7), ('ISO', DATE '2026-05-11')
), totals AS (
    SELECT basis, week20, week20 + 7 AS week21, count(DISTINCT city) AS cities,
           sum(delivered_items_inr) FILTER (WHERE date < week20 + 7) AS prior_inr,
           sum(delivered_items_inr) FILTER (WHERE date >= week20 + 7) AS current_inr
    FROM windows JOIN analysis.orders_city_day ON date BETWEEN week20 AND week20 + 13
    GROUP BY basis, week20
)
SELECT *, current_inr - prior_inr AS change_inr,
       100.0 * (current_inr - prior_inr) / nullif(prior_inr, 0) AS change_pct
FROM totals ORDER BY basis DESC;
