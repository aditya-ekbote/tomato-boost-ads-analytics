# Kolkata checkout incident | August 2026

**Kolkata lost ₹396,176 from study week 20 to 21.** The strongest lead is a surge in Android 7.4.0 UPI failures from August 24 through 29. The excess failure count, the accounting breakdown and the recovery scenarios measure different things and must not be added.

![UPI rates and GMV changes](charts/payment_incident.png)

## What changed

From August 17–23 to August 24–30, India gained ₹114,736 (+0.67%). The other eight cities gained ₹510,912 combined. Kolkata went from ₹1,895,020 to ₹1,498,844 (−20.91%). All weeks start Monday IST. These are study weeks counted from April 6.

| Component | Week 20 | Week 21 | GMV contribution |
|---|---:|---:|---:|
| Sessions | 19,664 | 19,382 | −₹24,474.17 |
| Deliveries per session | 17.006% | 13.951% | −₹334,263.23 |
| Delivered item value per delivery | ₹566.69 | ₹554.31 | −₹37,438.60 |
| Total change | | | −₹396,176.00 |

Sessions × deliveries per session × average item value equals GMV. The primary bridge averages all six sequences of factor changes. A second calculation uses separate session and order facts, expands the product and splits pair and triple interactions equally. Exact fractions reconcile to each of nine cities and India before rounding. Sessions have no individual order key. This breakdown describes aggregate outcomes.

Conversion explains 84.4% of the loss. Attempts fell 3,523 → 3,485. Failures rose 53 → 648, cancellations 126 → 133 and deliveries fell 3,344 → 2,704. The missing 640 deliveries reconcile to 38 fewer attempts, 595 more failures and seven more cancellations. Splitting conversion further gives −₹335,651 from failure share, −₹4,711 from cancellation share and +₹6,099 from attempts per session.

## When and where it happened

| Cohort | Failed / attempts | Failure rate |
|---|---:|---:|
| Kolkata Android UPI, Aug 17–22 | 18 / 1,209 | 1.49% |
| Kolkata Android 7.4.0 UPI, Aug 24–29 | 606 / 940 | 64.47% |
| Same dates, Kolkata Android 7.3.5 UPI | 4 / 323 | 1.24% |
| Same dates, Kolkata 7.4.0 other methods | 12 / 434 | 2.76% |
| Same dates, Kolkata iOS UPI | 10 / 596 | 1.68% |
| Same dates, Kolkata web UPI | 2 / 143 | 1.40% |
| Same dates, other cities Android UPI | 166 / 9,134 | 1.82% |
| Kolkata Android 7.4.1 UPI, Aug 30 | 5 / 260 | 1.92% |
| Kolkata Android UPI, Aug 31–Sep 5 | 18 / 1,218 | 1.48% |

On August 24, 37 of 62 UPI attempts failed on 7.4.0. Daily rates stayed between 58.75% and 68.42% through August 29, ending with 143 failures in 219 attempts. Version 7.4.1 appears on Sunday and 7.3.5 resumes the following week. A change of date coincides with the version change. Recovery alone cannot prove that an app fix caused it.

The affected cohort also had 16 cancellations and 318 deliveries. Failures touched 117 of 120 restaurants. All 120 still delivered and 88 lost GMV. All eight cuisines declined. Pizza lost ₹113,352, Chinese ₹67,936 and North Indian ₹53,724. The largest individual falls were Kol Pizza Kitchen 55 (₹29,952), 76 (₹20,987) and 73 (₹17,961). Android fell ₹323,365 and UPI fell ₹361,891. These overlapping cuts cannot be summed.

Rain increased from 90.8 to 240.7 mm, no local festival was flagged and sessions fell 1.43%. Weather may have affected demand. The contrast between simultaneous payment methods and versions is more specific to checkout. In week 22 the city recorded 56 failures in 3,419 attempts and ₹1,838,659 GMV, recovering 85.8% of the loss. GMV remained below week 20 through the observation period.

## How much might have been recovered?

The 606 failed baskets contained ₹356,833 in items. Clean order IDs are unique. All 606 had a customer ID. Grouping adjacent failures within 24 hours for the same customer and restaurant found zero repeat failures. No subsequent same-restaurant delivery appeared within 24 hours across payment methods or platforms. This cannot detect other-restaurant recovery, changed IDs, abandoned baskets or later purchases. Missing identifiers would be excluded from recovery credit.

Use concurrent 7.3.5 as the closest local comparison. At 4 failures per 323 attempts, about 11.6 of 940 attempts might have failed normally, leaving **594.4 excess failures**. Of 319 nonfailed comparison attempts, 308 delivered. Apply that 96.55% delivery share to allow for cancellations. Apply the same excess fraction to eligible failures and their recorded item value, assuming that basket size is unrelated to recoverability.

| Assumed share still unreplaced | Potential deliveries | Potential GMV |
|---|---:|---:|
| 50% | 287 | ₹168,955 |
| 75% | 430 | ₹253,433 |
| 100% | 574 | ₹337,910 |

The 75% case is illustrative. The data does not estimate that fraction. Across five baselines and three assumptions the scenarios yield **588–594 excess failures, 280–578 potential deliveries and ₹164,949–₹340,397 potential GMV**. These are sensitivity cases, not statistical bounds. Actual recovery could be lower, including zero if all demand was replaced. Different version adoption and weekday mix may bias the baseline. This exercise targets only 7.4.0 UPI. It does not assign the entire week-over-week movement to payments.

## Operational follow-up

Review August 24–30 app rollout logs, payment provider response codes, UPI routing, retry identifiers and client telemetry. Compare backend settlements with logged statuses. A client defect, routing outage or instrumentation change remains possible. Track attempts and failure shares by city, version and method during staged releases.

[Notebook](../analysis/week21_analysis.ipynb) · [Exact comparisons](../analysis/results/payment_comparisons.csv) · [Daily timeline](../analysis/results/incident_timeline.csv) · [Scenarios](../analysis/results/payment_incident_results.csv) · [Restaurant detail](../analysis/results/restaurant_changes.csv) · [Cuisine detail](../analysis/results/cuisine_changes.csv)
