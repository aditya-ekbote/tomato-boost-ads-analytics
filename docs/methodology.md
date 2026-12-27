# How to interpret the results

## Three returns

The sales team claims 3×. Its exact attribution policy is missing. Under the provisional 24-hour rule, the full six months credit ₹24,289,200 against ₹7,774,394.02 in recorded clicks, yielding 3.124×. Restricting the click dates and cities to the rollout comparison credits ₹4,887,827 against ₹1,632,699.22, yielding 2.994×. Matching prevents a geography or period change from masquerading as a change in methodology.

## Staggered rollout

Bengaluru, Chennai, Hyderabad and Pune launched on June 1. Ahmedabad, Delhi, Jaipur, Kolkata and Mumbai launched on July 27. Include all restaurants, including non-advertisers, to capture substitution within each city. Compare April 6 through May 24 with June 1 through July 19. Exclude the weeks around first recorded ads before both official launches. The later cities are still unexposed during the comparison.

For each city take the change in average weekly deliveries or GMV. Subtract the mean change of later cities from the mean change of early cities. Multiply by 28 early-city weeks. Weekly GMV rose by about ₹63,982 per early city and ₹33,170 per comparison city. The resulting estimate is ₹862,731.40, or 0.528× of matched spend.

Approximate 95% Welch intervals use independent city-level changes, unequal variances and fixed observed spend. Four versus five cities is a small sample. Delivery uncertainty spans −333 to 3,363 and GMV spans −₹542,600 to ₹2,268,062. A pre-launch placebo comparison produced ₹28,938 per city-week versus ₹30,812 in the main estimate. Extending the earlier trend reverses the sign. Neither observed attribution nor this design identifies a reliable restaurant-level causal return. See the [study](../reports/causal_inference_report.md) and [sensitivity table](../analysis/results/robustness_results.csv).

## Checkout investigation

Compare August 17–23 with August 24–30. Study weeks start April 6. Sum delivered items separately from sessions and reconcile all nine cities. Decompose GMV into sessions × deliveries per session × AOV. Change one input at a time in each of six possible sequences and average contributions to share interaction terms. The Kolkata loss is ₹24,474 from session volume, ₹334,263 from conversion and ₹37,439 from basket value after rounding.

Attempts fell 38, payment failures grew 595 and cancellations grew seven. Together these account for 640 fewer deliveries. Do not add the failure impact to the conversion component. Compare Android UPI versions, other payment methods and cities, then inspect recovery. Android 7.4.0 UPI had 606 failures in 940 attempts versus four in 323 on 7.3.5 during the same six days. Rainfall also increased. Without payment traces and retries, neither technical cause nor recoverable GMV can be established. [Evidence](../reports/root_cause_report.md).

## Bonus analyses

- [Allocation](../reports/budget_optimization_report.md) uses click-weighted shrinkage, declining marginal yield assumptions and campaign caps. Later-period rank stability evaluates the ordering. A spending experiment must evaluate financial effects.
- [Forecasts](../reports/forecasting_report.md) compare five methods with rolling origins, reserve the final four origins for checking selection and use matured prediction errors for daily intervals.
- [Replay](../reports/anomaly_detection_report.md) uses earlier weekday medians, robust dispersion and contemporaneous peer cells. The incident label enters only after detection. Unlabelled alerts cannot provide a false-positive rate.
