-- One row per failing key. Each statement must return no rows.
-- test: City-day order totals
WITH expected AS (
 SELECT city,date,count(*) attempts,countif(status='delivered') delivered,
 countif(status='cancelled') cancelled,countif(status='payment_failed') payment_failed,
 sum(gmv_inr) delivered_items_inr FROM mart.fct_order GROUP BY ALL
)
SELECT * FROM expected FULL JOIN analysis.orders_city_day
USING(city,date,attempts,delivered,cancelled,payment_failed,delivered_items_inr)
WHERE expected.city IS NULL OR orders_city_day.city IS NULL;

-- test: Campaign-day spend and impression reconciliation
WITH clicks AS (
 SELECT campaign_id,date,count(*) clicks,sum(cost_inr) spend_inr FROM mart.fct_click GROUP BY ALL
), expected AS (
 SELECT campaign_id,date,clicks,spend_inr,impressions,viewable_impressions
 FROM clicks FULL JOIN mart.fct_impression USING(campaign_id,date)
)
SELECT * FROM expected e FULL JOIN analysis.campaign_day d USING(campaign_id,date)
WHERE (e.clicks,e.spend_inr,e.impressions,e.viewable_impressions)
 IS DISTINCT FROM (d.clicks,d.spend_inr,d.impressions,d.viewable_impressions)
 OR e.date IS NULL OR d.date IS NULL;

-- test: Credit eligibility
SELECT b.order_id FROM mart.bridge_credit b
LEFT JOIN clean.orders o USING(order_id) LEFT JOIN clean.ad_clicks c USING(click_id)
WHERE o.order_id IS NULL OR c.click_id IS NULL OR o.status!='delivered'
 OR o.customer_id IS NULL OR o.customer_id!=c.customer_id OR o.restaurant_id!=c.restaurant_id
 OR o.order_ts<=c.click_ts OR o.order_ts>c.click_ts+INTERVAL '24 hours';

-- test: Credit totals carried to campaign grain
WITH base AS (
 SELECT count(DISTINCT order_id) AS n, count(DISTINCT click_id) AS converted,
 sum(items_value_inr) AS amount FROM mart.bridge_credit JOIN clean.orders USING(order_id)
)
SELECT * FROM base WHERE (n,converted,amount) IS DISTINCT FROM
 (SELECT row(sum(attributed_orders),sum(converted_clicks),sum(attributed_inr)) FROM mart.fct_campaign_day);

-- test: Calendar coverage of scheduled campaign boundaries
SELECT campaign_id FROM clean.campaigns
WHERE start_date NOT IN (SELECT date FROM mart.dim_date)
 OR end_date NOT IN (SELECT date FROM mart.dim_date);

-- test: Campaign daily owner
SELECT d.campaign_id FROM analysis.campaign_day d ANTI JOIN
 (SELECT campaign_id,restaurant_id,city FROM clean.campaigns JOIN clean.restaurants USING(restaurant_id))
 USING(campaign_id,restaurant_id,city);
