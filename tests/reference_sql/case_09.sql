SELECT campaign_id AS label, sum(clicks) AS amount FROM analysis.campaign_day WHERE month(date)=8 GROUP BY 1 ORDER BY 2 desc nulls last,1 LIMIT 5;
