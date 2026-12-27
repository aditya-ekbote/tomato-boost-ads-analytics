-- City names come from the calendar. Launch dates come from datasets/README.md.
CREATE TABLE clean.cities AS
SELECT DISTINCT city, CASE WHEN city IN ('Bengaluru','Hyderabad','Pune','Chennai')
    THEN DATE '2026-06-01' ELSE DATE '2026-07-27' END AS launch_date
FROM clean.calendar;

-- Collapse only rows agreeing on every other field. The key test rejects
-- disagreements, including two different non-null customer IDs.
CREATE TABLE clean.orders AS
WITH normalized AS (
    SELECT o.* REPLACE (CASE WHEN
        (o.city, r.city) IN (('Bangalore','Bengaluru'), ('Bombay','Mumbai'),
                             ('Calcutta','Kolkata'), ('New Delhi','Delhi'))
        THEN r.city ELSE o.city END AS city)
    FROM typed_orders o LEFT JOIN clean.restaurants r USING (restaurant_id)
)
SELECT DISTINCT * REPLACE (coalesce(customer_id, max(customer_id) OVER (PARTITION BY order_id)) AS customer_id)
FROM normalized;
