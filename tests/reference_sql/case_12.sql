SELECT date_trunc('month',date)::date AS label, sum(spend_inr) AS amount FROM analysis.campaign_day WHERE city='Ahmedabad' GROUP BY 1 ORDER BY 1 LIMIT 20;
