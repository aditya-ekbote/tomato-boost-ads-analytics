SELECT NULL AS label, count(distinct restaurant_id) AS amount FROM analysis.campaign_day WHERE city='Jaipur' and month(date)=9 and (impressions>0 or clicks>0);
