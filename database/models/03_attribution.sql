-- Group simultaneous clicks first so ASOF cannot choose an arbitrary winner.
CREATE OR REPLACE VIEW mart.bridge_credit AS
WITH instants AS (
    SELECT restaurant_id, customer_id, click_ts, min(click_id) AS click_id, count(*) AS ties
    FROM clean.ad_clicks GROUP BY ALL
)
SELECT o.order_id,i.click_id
FROM clean.orders o ASOF JOIN instants i
 ON o.restaurant_id=i.restaurant_id AND o.customer_id=i.customer_id AND o.order_ts>i.click_ts
WHERE o.status='delivered' AND i.ties=1 AND o.order_ts<=i.click_ts+INTERVAL '24 hours';

CREATE OR REPLACE VIEW mart.fct_campaign_day AS
WITH credit AS (
    SELECT campaign_id,click_ts::DATE AS date,count(*) AS attributed_orders,
           count(DISTINCT click_id) AS converted_clicks,sum(items_value_inr) AS attributed_inr
    FROM mart.bridge_credit JOIN clean.ad_clicks USING(click_id)
    JOIN clean.orders USING(order_id) GROUP BY ALL
)
SELECT d.*, coalesce(attributed_orders,0) AS attributed_orders,
       coalesce(converted_clicks,0) AS converted_clicks, coalesce(attributed_inr,0) AS attributed_inr
FROM analysis.campaign_day d LEFT JOIN credit USING(campaign_id,date);
