SELECT count(DISTINCT restaurant_id) AS advertisers
FROM analysis.campaign_day
WHERE impressions > 0 OR clicks > 0;
