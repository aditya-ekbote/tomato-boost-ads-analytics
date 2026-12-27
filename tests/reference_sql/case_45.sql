SELECT campaign_id AS label, sum(spend_inr) AS amount FROM analysis.campaign_day WHERE city='Pune' GROUP BY 1 ORDER BY 2 asc,1 LIMIT 4;
