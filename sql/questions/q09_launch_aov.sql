-- Actual exposure first. Scheduled date is included as a sensitivity check.
WITH launches AS (
    SELECT d.restaurant_id, min(d.date) AS first_activity, min(p.start_date) AS scheduled
    FROM analysis.campaign_day d JOIN clean.campaigns p USING (campaign_id)
    WHERE d.impressions > 0 OR d.clicks > 0 GROUP BY d.restaurant_id
), periods AS (
    SELECT restaurant_id, differs, basis, launch_day
    FROM (SELECT *, first_activity <> scheduled AS differs FROM launches) UNPIVOT (launch_day FOR basis IN (first_activity, scheduled))
), averages AS (
    SELECT basis, count(DISTINCT restaurant_id) AS restaurants,
           count(DISTINCT restaurant_id) FILTER (WHERE differs) AS different_dates,
           avg(items_value_inr) FILTER (WHERE order_ts::DATE < launch_day) AS before_inr,
           avg(items_value_inr) FILTER (WHERE order_ts::DATE >= launch_day) AS after_inr
    FROM clean.orders JOIN periods USING (restaurant_id)
    WHERE status = 'delivered' GROUP BY basis
)
SELECT *, after_inr - before_inr AS change_inr,
       100.0 * (after_inr - before_inr) / nullif(before_inr, 0) AS change_pct
FROM averages ORDER BY basis;

