CREATE TABLE analysis.campaign_day AS
WITH clicks AS (
    SELECT campaign_id, click_ts::DATE AS date, count(*) AS clicks, sum(cost_inr) AS spend_inr
    FROM clean.ad_clicks GROUP BY ALL
)
SELECT campaign_id, date, p.restaurant_id, r.city, i.impressions, i.viewable_impressions,
       c.clicks, c.spend_inr, p.daily_budget_inr,
       date BETWEEN p.start_date AND p.end_date AS in_schedule,
       date >= l.launch_date AS post_launch
FROM clicks c FULL JOIN clean.ad_impressions i USING (campaign_id, date)
JOIN clean.campaigns p USING (campaign_id)
JOIN clean.restaurants r USING (restaurant_id)
JOIN clean.cities l USING (city);

CREATE TABLE analysis.orders_city_day AS
SELECT city, order_ts::DATE AS date, count(*) AS attempts,
       countif(status='delivered') AS delivered,
       countif(status='cancelled') AS cancelled,
       countif(status='payment_failed') AS payment_failed,
       sum(IF(status='delivered', items_value_inr, 0)) AS delivered_items_inr
FROM clean.orders GROUP BY ALL;
