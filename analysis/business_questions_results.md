# Tomato Boost · 6 April to 4 October 2026 · IST

**Attributed ROAS is 3.12× under a 24-hour rule.** The export cannot verify Sales’ 3× methodology or tell us how many orders would have happened anyway. Kolkata lost ₹396,176 in study week 21 while national GMV rose ₹114,736.

| Question | Answer | SQL file | Explanation |
| --- | --- | --- | --- |
| Q1. Total GMV | ₹440,228,493.00 | [q01_total_gmv.sql](../sql/questions/q01_total_gmv.sql) | Sum item value on 766,975 delivered orders before subtracting discounts, excluding fees, cancelled and payment_failed. Working definition. |
| Q2. Restaurants running Boost | 411 restaurants | [q02_boost_restaurants.sql](../sql/questions/q02_boost_restaurants.sql) | Count distinct restaurant IDs with served impressions or clicks, including early activity. |
| Q3. Overall CTR | 2.2937% | [q03_overall_ctr.sql](../sql/questions/q03_overall_ctr.sql) | 804,876 clicks divided by 35,090,638 served impressions across the entire period. |
| Q4. Clicks leading to an order | 42,150 of 804,876 clicks (5.2368%) | [q04_converted_clicks.sql](../sql/questions/q04_converted_clicks.sql) | Count each converting click once across 42,176 delivered orders. Provisional 24h last click at the same restaurant by the same customer. |
| Q5. Actual ad spend | ₹7,774,394.02 | [q05_ad_spend.sql](../sql/questions/q05_ad_spend.sql) | Sum cost_inr on all recorded clicks, including early and over-budget charges. |
| Q6. Sales-reported ROAS | Sales claims 3×. Estimated attributed ROAS 3.1243× | [q06_sales_roas.sql](../sql/questions/q06_sales_roas.sql) | ₹24,289,200.00 delivered item value credited by 24h last click / ₹7,774,394.02 total spend. Sales methodology unverified. No incremental return inferred. |
| Q7. Highest city CTR | Ahmedabad · 3.3280% | [q07_city_ctr.sql](../sql/questions/q07_city_ctr.sql) | 73,929 clicks / 2,221,401 served impressions. Rank by ratio of city totals. |
| Q8. Best cuisine conversion | Pizza · 5.9632% | [q08_cuisine_conversion.sql](../sql/questions/q08_cuisine_conversion.sql) | 6,352 attributed delivered orders / 106,520 clicks across 53 restaurants. Provisional 24h last click, allowing multiple orders per click. |
| Q9. Advertiser AOV after launch | ₹583.62 → ₹573.52 (−₹10.10, -1.731%) | [q09_launch_aov.sql](../sql/questions/q09_launch_aov.sql) | Pooled delivered orders at 411 restaurants, split at first observed ad activity, launch day included after. Timing, seasonality and mix can confound the comparison. |
| Q10. Lowest Kolkata GMV week | 24–30 Aug 2026 · ₹1,498,844, down ₹396,176 (-20.906%) | [q10_kolkata_weekly_gmv.sql](../sql/questions/q10_kolkata_weekly_gmv.sql) | 17–23 Aug was ₹1,895,020. Compare the lowest of 26 Monday–Sunday delivered GMV totals with its preceding week. |
| Q11. Cancellation and payment failure | cancelled 32,060 (3.9486%), payment_failed 12,900 (1.5888%) | [q11_order_status.sql](../sql/questions/q11_order_status.sql) | Each status count divided by all 811,935 unique attempts, including delivered orders. |
| Q12. Highest spender | Che Street Food Kitchen 93 (RCHE093), Chennai · ₹40,783.67 | [q12_top_spender.sql](../sql/questions/q12_top_spender.sql) | Rank restaurants by total recorded click charges. |
| Q13. Top 10% spend share | 19.2562% · ₹1,497,052.76 of ₹7,774,394.02 | [q13_top_decile_spend.sql](../sql/questions/q13_top_decile_spend.sql) | Rank by spend descending. Round 10% of 411 paying restaurants up to 42. Break ties by restaurant ID ascending. |
| Q14. All-India GMV, weeks 20 → 21 | ₹17,249,386 → ₹17,364,122 (+₹114,736, +0.6652%) | [q14_india_weekly_gmv.sql](../sql/questions/q14_india_weekly_gmv.sql) | All nine cities, study weeks 17–23 and 24–30 Aug. Divide change by week 20. ISO alternative 11–17 and 18–24 May gives ₹16,600,390 → ₹16,482,236 (−₹118,154, -0.7118%). |
| Q15. Distinct converting customers | 34,483 customers | [q15_distinct_customers.sql](../sql/questions/q15_distinct_customers.sql) | Count distinct customers across all credited delivered orders, same restaurant and customer, strictly after click within the provisional 24h window. |

## Q7 · City CTR

| City | Served impressions | Clicks | CTR |
| --- | --- | --- | --- |
| Ahmedabad | 2,221,401 | 73,929 | 3.3280% |
| Mumbai | 2,633,825 | 73,812 | 2.8025% |
| Chennai | 4,367,656 | 118,891 | 2.7221% |
| Kolkata | 2,384,405 | 62,888 | 2.6375% |
| Hyderabad | 4,857,863 | 110,416 | 2.2729% |
| Jaipur | 3,613,159 | 81,418 | 2.2534% |
| Pune | 5,289,426 | 103,396 | 1.9548% |
| Bengaluru | 6,035,995 | 112,869 | 1.8699% |
| Delhi | 3,686,908 | 67,257 | 1.8242% |

## Q8 · Cuisine conversion

| Cuisine | Clicks | Attributed orders | Orders / clicks | Restaurants with clicks |
| --- | --- | --- | --- | --- |
| Pizza | 106,520 | 6,352 | 5.9632% | 53 |
| Street Food | 106,404 | 6,110 | 5.7423% | 53 |
| Chinese | 89,556 | 4,761 | 5.3162% | 43 |
| Healthy | 108,399 | 5,677 | 5.2371% | 57 |
| South Indian | 76,598 | 3,987 | 5.2051% | 42 |
| Desserts | 98,356 | 4,958 | 5.0409% | 52 |
| North Indian | 113,895 | 5,532 | 4.8571% | 57 |
| Biryani | 105,148 | 4,799 | 4.5640% | 54 |

## What changes with the attribution window?

The [ads specification](../datasets/metric_spec.md) leaves the window, revenue basis, impression type and order eligibility open. We use [Day 1 conventions](../database/metric_definitions.md). For each delivered order with a customer ID, credit the latest strictly earlier click by that customer at the same restaurant within the inclusive window. Skip ties at the latest timestamp. No platform filter. Every recorded click stays in the denominator.

| Window | Converted clicks | Delivered orders | Unique customers | Attributed GMV | ROAS |
| --- | --- | --- | --- | --- | --- |
| 1 h | 1,749 | 1,749 | 1,730 | ₹1,004,887 | 0.1293× |
| 24 h | 42,150 | 42,176 | 34,483 | ₹24,289,200 | 3.1243× |
| 168 h | 50,907 | 51,078 | 39,927 | ₹29,440,017 | 3.7868× |

At 24 hours, 26 additional orders share a credited click with another order. Q4 measures the share of clicks converting. Q8 counts every credited order. The window comparison uses the same spend and observation cutoff, so longer windows have more incomplete follow-up.

## Interpretation and data limits

- No restaurant go-live timestamp exists. First served impression or click is the earliest observable exposure. For 229 advertisers this differs from scheduled start. Using scheduled dates gives ₹583.56 before and ₹573.48 after (-1.728%). Orders weight the averages, so high-volume restaurants contribute more. Voluntary participation, unequal observation periods, promotions and seasonality prevent causal interpretation.

- Study week 1 begins Monday 6 April. Study week 21 coincides with Kolkata’s minimum. ISO week 21 is in May. The spec does not settle numbering. Neither comparison identifies the cause.

- The [quality audit](../database/data_quality_summary.md) reconciled 1,200 duplicate order IDs and 369 raw city aliases. The 382 delivered orders without customer IDs contribute to GMV but cannot be matched. The 8,876 final-day clicks lack full 24-hour follow-up. No direct click-to-order link exists.

- Included 368 pre-schedule clicks, of which 36 precede city launch. Charges exceeded daily budgets on 1,408 campaign days. Billing corrections and budget history are unavailable.

## Verification

Run `python analysis/run_questions.py` from the project root. The script reads the existing DuckDB file without writing to it. It reconciles GMV and weekly values against orders, spend against raw charges and daily totals, CTR against city volumes, and advertiser counts against the union of impression and click activity. An independent ASOF join reproduces the 24-hour counts and attributed value. Percentage checks use unrounded inputs.
