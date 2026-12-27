-- Aggregate independently to avoid repeating daily impressions.
WITH totals AS (
    SELECT (SELECT count(*) FROM clean.ad_clicks) AS clicks,
           (SELECT sum(impressions) FROM clean.ad_impressions) AS served
)
SELECT *, 100.0 * clicks / nullif(served, 0) AS ctr_pct FROM totals;
