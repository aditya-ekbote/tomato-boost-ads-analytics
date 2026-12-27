WITH spend AS (
    SELECT restaurant_id, sum(cost_inr) AS paid
    FROM clean.ad_clicks GROUP BY restaurant_id HAVING sum(cost_inr) > 0
), ranked AS (
    SELECT *, row_number() OVER (ORDER BY paid DESC, restaurant_id) AS position,
           count(*) OVER () AS advertisers FROM spend
)
-- Round fractional group size up. Restaurant ID resolves equal spend.
SELECT count(*) FILTER (WHERE position <= ceil(advertisers / 10.0)) AS top_count,
       max(advertisers) AS advertisers,
       sum(paid) FILTER (WHERE position <= ceil(advertisers / 10.0)) AS top_inr,
       sum(paid) AS total_inr, 100.0 * top_inr / nullif(total_inr, 0) AS share_pct
FROM ranked;
