SELECT city, sum(impressions) AS served, sum(clicks) AS clicks,
       100.0 * sum(clicks) / nullif(sum(impressions), 0) AS ctr_pct
FROM analysis.campaign_day
GROUP BY city ORDER BY ctr_pct DESC, city;
