# Boost metrics

Sources are the [ads specification v0.3](../datasets/metric_spec.md), [export notes](../datasets/README.md) and [business questions](../datasets/questions.md). The specification explicitly leaves revenue, eligibility, window and impression choice open. The working rules below are proposals. Only descriptive counts, sums and flags are materialized.

| Metric | Source meaning | Working rule and reason |
| --- | --- | --- |
| Orders | README describes attempts. Spec does not select statuses. | Count unique clean order IDs as attempts. Use delivered only for completed orders and value so failed transactions cannot inflate revenue. |
| Cancelled orders | README status cancelled | Count cancelled attempts. Divide by all attempts for cancellation share. Exclude from completed orders and GMV. |
| Payment failures | README status payment_failed | Count as attempts only. Divide by all attempts for failure share. Exclude from conversions and GMV. |
| GMV | Value of orders. No explicit cancellation, fee or discount rule. | Proposed gross item value is sum of delivered items_value_inr before subtracting discounts, excluding delivery fees. This isolates merchandise. Also compare items less discounts and items less discounts plus fees. Verify whether items are already net and who funds discounts. None establishes platform revenue. |
| AOV | Undefined in spec | Divide the chosen delivered GMV by delivered orders from the same population. |
| Impressions | README distinguishes served and viewable | Sum impressions for served exposure. Sum viewable_impressions separately. Viewability threshold is unknown. Never add both. |
| Clicks | One exported Boost click per row | Count validated click IDs, including repeat clicks. No individual impression ID exists. |
| Ad spend | What restaurants paid for clicks | Sum cost_inr once per click, per README. Bids and daily budgets are planning fields. Include early charges for reconciliation and show matched schedule-only figures separately. |
| CTR | Clicks divided by impressions | Divide total clicks by total served impressions for the same campaign days. Served covers all opportunities. Label a viewable-denominator variant separately since clicks cannot be linked to specific views. |
| Attributed orders | Orders from ad clicks. No matching rule or window specified. | Use the provisional matching rule below only for an explicitly labeled estimate. |
| Conversion rate | Orders divided by clicks | Use attributed delivered orders divided by eligible clicks. For the distinct question about the share of clicks converting, divide distinct credited click IDs by clicks. One click may precede multiple orders. |
| ROAS | Ad-driven order revenue divided by spend. Sales reports 3×. | A descriptive proxy is attributed delivered item value divided by cost of all clicks in the cohort, including nonconverters. Sales provides no exact revenue basis, attribution logic or reproducible calculation. Verify these before claiming replication. |
| Incremental orders | Undefined directly. Spec defines incremental ROAS using revenue created by Boost. | Observed delivered orders less estimated delivered orders without Boost over the same period and population. This is an estimated difference, not an observed status. |
| Incremental ROAS | Revenue that would not have occurred without Boost divided by spend | Divide estimated incremental value by corresponding spend. Label the revenue basis. Rollout dates and voluntary adoption require a credible comparison group and checks of prior trends and early exposure. Attribution alone cannot establish lift. |
| Active campaign | A running campaign | Treat start through end inclusive as scheduled days. Measure actual activity separately from clicks or impressions. No pause log is supplied. |

## Proposed attribution for later review

There is no click ID on orders. Match nonmissing customer_id and restaurant_id. Credit only the most recent strictly earlier click within 24 hours, including exactly 24 hours. A short window limits stale matches for meals. Compare 1 hour and 7 days. These windows are assumptions. Exclude equal timestamps because sequence is unknown. Flag ties at the latest eligible time as ambiguous and leave them uncredited. Never join on customer alone or count an order twice. No platform restriction is specified.

Use click-date cohorts, retaining all eligible click costs. Flag incomplete follow-up at the October 4 cutoff and compare fully observed cohorts. Apply identical cohort filters to numerators and denominators. Compute ratios from summed components and return NULL for zero denominators.

## Time and week 21

Times are IST. The specification says calendar week without naming a convention. Use Monday–Sunday with explicit date ranges. ISO week 21 is May 18–24, 2026 (week 20 is May 11–17). Counting April 6 as the start of study week 1 gives August 24–30 for week 21 and August 17–23 for week 20. Verify which comparison is intended before interpreting the decline. The questions mention Kolkata but do not establish the cause.

## Implementation and checks

The primary measures above are the adopted project conventions for this export. The original specification leaves the attribution policy and revenue components open. The [semantic layer](../semantic_layer/metrics.yml) implements these choices. The [mart](../docs/data_model.md) exposes delivered GMV and a separate implementation of last-click matching. Tests compare all credited order and click pairs with Q6.

For Q4, divide converted_clicks by total clicks. For Q8, divide attributed_orders by clicks. Report both as percentages. For attributed ROAS use attributed_inr divided by spend_inr, a multiple. Aggregate components before dividing. Undefined ratios remain NULL.

Incremental ROAS uses the four early cities from June 1 through July 19 against April 6 through May 24, with the five later cities as controls. Subtract the later cities’ average change in delivered GMV per city from the early cities’ average change. Multiply by four and divide by early-city click spend over the seven post-launch weeks. This estimate depends on the comparison trend and cannot be applied automatically to individual campaigns.

[Alternative definitions and measured sensitivity](../reports/sql_validation_report.md)
