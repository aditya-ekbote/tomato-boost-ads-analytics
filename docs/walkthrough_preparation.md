# Walkthrough preparation

Start with the [executive brief](../reports/executive_readout.pdf). Keep the [five-minute sequence](demo_script.md), [interview answers](interview_questions.md) and [first-pass error record](../reports/ai_error_analysis_initial.md) open locally.

## What decision are we making?

Restaurants pay per click. A customer who already planned to reorder may click an ad first. That delivery earns attribution even if advertising did nothing. The decision is whether Tomato can promise new demand, raise click prices or shift spending based on credited sales. Recommend transparent reporting now and randomized pilots before a wider pricing change.

## Defend the estimate without overselling it

1. Compare early and later markets during the same dates. This removes common changes such as broad seasonal demand under the parallel-trends assumption. Contrast all restaurants so voluntary purchase and within-city substitution do not define who enters the analysis.
2. Remove the transition weeks. The June 1 launch had some ads in late May, and a few comparison ads appeared before July 27. The seven-week follow-up ends July 19.
3. Explain the subtraction. Average weekly GMV rose by ₹63,982 per early city versus ₹33,170 per comparison city. Apply the unrounded gap to 28 early-city weeks. Divide ₹862,731 by ₹1,632,699 of observed matched charges to get 0.528×.
4. Show the matched 2.994× attributed proxy alongside 0.528×. The first credits linked purchases and the second estimates the change beyond the comparison group. Do not call their difference a measured cannibalization rate.
5. Show why the result could be wrong. A pre-launch comparison gave almost as large a gap. Extending the pre-trend reverses the sign. Launch order was not randomized. Nine independent city changes provide limited precision. The approximate 95% interval of −0.332× to 1.389× permits harm and gain. It does not account for systematic bias. This is inconclusive evidence of lift, not proof of zero lift.

## Diagnose the incident

National weekly GMV rose ₹114,736. Kolkata lost ₹396,176. Delivery conversion moved from 17.01% to 13.95%. The conversion component accounts for 84.4% of the local loss. City failures rose 53 to 648, and 606 failures occurred among 940 Android 7.4.0 UPI attempts. Compare 7.3.5 in the same city on the same days, then the following week and other payment methods. Version concentration and recovery strengthen the checkout hypothesis. Rainfall rose too. Only release, gateway and retry logs could isolate the mechanism and reveal how many failed purchases were later completed.

## Show a real analyst failure

Use case 30. “Percentage change in GMV from July to August” initially prompted a request for a valid city. The parser mistook “in GMV” for a location. The independent reference gave ₹74,463,081 and ₹77,891,339. The corrected parser recognizes metric names after a preposition. The change is +₹3,428,258 or +4.6040%. Show the original trace before the successful rerun. There were two false clarifications on the first 60 cases. Never describe the rerun as unseen accuracy.

## Explain the engineering

- **Grain.** One order attempt per ID, one click per ID, one impression record per campaign-day. Joining raw clicks to all daily impressions would repeat impressions. The attribution bridge permits at most one click per credited order. Aggregate before joining. Count distinct converting clicks separately.
- **Safety.** The model proposes bounded intent. Approved expressions generate SQL. The validator checks functions, sources and joins. DuckDB is read-only, restricts external access and applies a time limit. Ask “Show sales” and “Delete all orders” to demonstrate clarification and refusal.
- **Restaurant scope.** The process chooses one ID and checks it before loading cached data. Query filters and the final frame enforce ownership. URL edits cannot select another ID. Anyone with network access to the internal service could still access internal analytics. Real hosting needs access controls.
- **Simulator.** An extra rupee receives less assumed yield at higher spend. Campaign caps and movement limits stop unlimited concentration. Later ranks were stable, but the suggested changes were never assigned experimentally.
- **Forecast.** Compare candidates at successive historical origins. Use matured errors to estimate uncertainty. Report empirical coverage. A 95% label cannot guarantee 95% future performance.
- **Monitor.** Compare previous weekdays and peer payment cells. Score volume-qualified deviations, rank disjoint checkout cells and show recovery. The known case was used after detection. Without complete incident labels, precision and recall are unknown.

Conclude with a decision request to approve a small holdout experiment, obtain payment logs and correct sales messaging before changing prices.
