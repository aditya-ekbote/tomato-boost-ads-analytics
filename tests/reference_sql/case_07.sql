SELECT NULL AS label, 100.0*sum(clicks)/nullif(sum(impressions),0) AS amount FROM analysis.campaign_day WHERE campaign_id='CMP0161';
