# Metric decisions

The [original specification](../datasets/metric_spec.md) leaves choices open. These working conventions are implemented in the [metric registry](../semantic_layer/metrics.yml), [queries](../sql/questions/) and [full reference](../database/metric_definitions.md).

| Issue | Working rule | Why it matters |
|---|---|---|
| Orders and GMV | Count delivered orders and sum delivered item value before discounts, excluding fees. | Cancelled and payment-failed attempts remain in the funnel. GMV differs from net receipts or profit. |
| Failures and cancellations | Divide each status count by all deduplicated attempts. | A retry can be a separate attempt. |
| AOV | Delivered GMV divided by deliveries. | Each delivery receives equal weight. |
| Spend and advertisers | Sum click charges. Count distinct restaurants with served impressions or clicks. | Schedules and allocated budgets cannot prove activity or actual charges. |
| CTR | All clicks divided by served impressions, using sums. | Viewable impressions give 3.5242% versus 2.2937% served. Never average campaign rates. |
| Credit | Same identified customer and restaurant, strictly earlier latest click within 24 hours, no tied latest timestamps. | Missing customers stay in totals. Attribution uses click date and final-day follow-up is incomplete. |
| Click conversion | Q4 counts distinct converting clicks. Q8 and dashboard conversion count attributed deliveries per click. | One click can receive several deliveries. This accounts for 42,150 versus 42,176. |
| Platform conversion | Deliveries per session from consistent city and date totals. | Ad impressions do not measure platform traffic. |
| Attributed ROAS | Credited GMV / recorded spend. | Organic demand may receive credit. Sales policy remains unverified. |
| Incremental ROAS | Early-city excess GMV change relative to later cities / matched early spend. | Only the validated rollout window is supported. |
| Time and launch | IST Monday weeks from April 6. Q9 uses first observed activity. Impact uses city availability with transition weeks excluded. | ISO numbering and scheduled campaign starts answer different questions. |
| Missing and sparse values | Leave undefined ratios blank. Round the advertiser decile up, resolving ties by ID. | Zero traffic cannot support a rate. |

[Window sensitivity and alternative definitions](../analysis/business_questions_results.md) document why the primary answers should travel with their scope.
