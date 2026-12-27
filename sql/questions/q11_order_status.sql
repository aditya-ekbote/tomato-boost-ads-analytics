SELECT status, count(*) AS attempts,
       100.0 * count(*) / sum(count(*)) OVER () AS share_pct
FROM clean.orders GROUP BY status ORDER BY status;
