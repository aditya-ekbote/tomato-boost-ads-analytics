WITH spend AS (
    SELECT restaurant_id, sum(cost_inr) AS spend_inr
    FROM clean.ad_clicks GROUP BY restaurant_id
)
SELECT restaurant_id, name, city, spend_inr
FROM spend JOIN clean.restaurants USING (restaurant_id)
QUALIFY rank() OVER (ORDER BY spend_inr DESC) = 1;
