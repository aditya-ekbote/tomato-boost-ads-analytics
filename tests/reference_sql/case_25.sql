SELECT city AS label, 100.0*sum(clicks)/nullif(sum(impressions),0) AS amount FROM analysis.campaign_day WHERE month(date)=7 GROUP BY 1 ORDER BY 2 desc nulls last,1 LIMIT 20;
