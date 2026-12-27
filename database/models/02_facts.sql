CREATE OR REPLACE VIEW mart.fct_order AS
SELECT *, order_ts::DATE AS date,
       IF(status='delivered',items_value_inr,0) AS gmv_inr FROM clean.orders;

CREATE OR REPLACE VIEW mart.fct_click AS
SELECT c.*, r.city, click_ts::DATE AS date
FROM clean.ad_clicks c JOIN mart.dim_restaurant r USING(restaurant_id);

CREATE OR REPLACE VIEW mart.fct_impression AS
SELECT i.*, p.restaurant_id, r.city FROM clean.ad_impressions i
JOIN mart.dim_campaign p USING(campaign_id)
JOIN mart.dim_restaurant r USING(restaurant_id);

CREATE OR REPLACE VIEW mart.fct_session AS SELECT * FROM clean.sessions;
