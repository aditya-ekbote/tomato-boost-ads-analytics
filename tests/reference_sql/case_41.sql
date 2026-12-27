SELECT date AS label, sum(spend_inr) AS amount FROM analysis.campaign_day WHERE city='Chennai' and date between '2026-08-31' and '2026-09-06' GROUP BY 1 ORDER BY 1 LIMIT 20;
