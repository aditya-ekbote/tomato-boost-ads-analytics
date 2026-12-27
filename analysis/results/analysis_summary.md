# Tomato Boost | Day 7 evidence review

## New checks and decisions

- [Rollout diagnostics](../../reports/causal_inference_report.md) confirm the original estimate. All seven weekly post-launch intervals include zero for both outcomes. Weather and festival adjustment increases the weekly GMV difference to ₹35,510 per city, while continuing the pre-launch trend gives −₹11,891. Run a randomized geographic holdout before promising incremental returns.
- [Payment investigation](../../reports/root_cause_report.md) independently reconciles every city and India exactly. With same-day 7.3.5 as the benchmark and an illustrative 75% of eligible demand unreplaced, the model gives about 430 potential deliveries and ₹253,433 in potentially recoverable GMV. The 15 scenarios range from ₹164,949 to ₹340,397. The measured loss remains ₹396,176.
- [Event study](event_study.csv) · [Robustness checks](robustness_results.csv) · [Incident scenarios](payment_incident_results.csv) · [Executive charts](../../reports/charts/overview.png)

**The rollout does not establish a 3× incremental return.** The central estimate is ₹0.53 of additional delivered item value per rupee spent. It is sensitive to how we account for pre-existing growth. **The week 21 loss was local.** Kolkata lost ₹396,176 while India gained ₹114,736. Failed UPI payments on one Android version are the strongest lead.

## 1 · What did Boost add?

The comparison covers **four early cities, June 1–July 19, 2026**. It measures the net change across all 480 eligible restaurants, including any displacement from nonadvertisers. No estimate is extrapolated to the full six months. [Metric conventions](../../database/metric_definitions.md) count delivered items before subtracting discounts, excluding fees, cancellations and failed attempts. GMV is neither profit nor platform commission.

| Outcome | Estimate | Approximate 95% interval |
|---|---:|---:|
| Additional deliveries | +1,515 | −333 to +3,363 |
| Additional GMV | +₹862,731 | −₹542,600 to +₹2,268,062 |
| Incremental GMV / spend | 0.53× | −0.33× to 1.39× |

The [sales specification](../../datasets/metric_spec.md) reports **3×**, or **2.47× above** the point estimate. Its exact rules are unknown. Under Day 1’s provisional 24-hour last-click rule, clicks in the same four cities and dates receive credit for ₹4,887,827 on ₹1,632,699.22 spent, or **2.99×**. The full-export proxy is 3.12×. Customers may have ordered anyway. Neither the gap nor the two ratios identify which individual orders were incremental.

### Coverage and selection

Launch is the documented date of availability. The earliest observed ad may reflect testing or early access. Each city has 120 eligible restaurants. Weeks count full weeks before and from the documented date through October 4.

| City | Launch | First ad | Before / after | Ran / never in export | Ran in test |
|---|---|---|---|---|---:|
| Bengaluru | Jun 1 | Jun 1 | 8 / 18 | 42 / 78 | 42 |
| Chennai | Jun 1 | May 30 | 8 / 18 | 46 / 74 | 46 |
| Hyderabad | Jun 1 | Jun 1 | 8 / 18 | 44 / 76 | 44 |
| Pune | Jun 1 | May 29 | 8 / 18 | 41 / 79 | 41 |
| Ahmedabad | Jul 27 | Jul 25 | 16 / 10 | 49 / 71 | 0 |
| Delhi | Jul 27 | Jul 24 | 16 / 10 | 44 / 76 | 0 |
| Jaipur | Jul 27 | Jul 25 | 16 / 10 | 53 / 67 | 0 |
| Kolkata | Jul 27 | Jul 25 | 16 / 10 | 43 / 77 | 0 |
| Mumbai | Jul 27 | Jul 27 | 16 / 10 | 49 / 71 | 0 |

All 1,638 city-days have coverage. Four restaurant-weeks without attempts at three merchants fall outside the comparison. No exclusions were needed. [Restaurant roster](restaurant_groups.csv) identifies all 173 test advertisers, 307 other early-city restaurants and 600 untreated controls. Voluntary purchase makes a direct buyer versus nonbuyer comparison vulnerable to selection bias.

### How the comparison works

Use April 6–May 24 as baseline and compare the same seven post-launch weeks in both groups. Omit weeks 8 and 16 because some ads ran before official launch. No control ads occurred in the chosen windows. After July 27 every city had access.

| Mean per city-week | Early before | Early after | Later before | Later after | Early change less later change |
|---|---:|---:|---:|---:|---:|
| Deliveries | 3,208.79 | 3,315.04 | 3,179.06 | 3,231.20 | +54.11 |
| GMV (₹) | 1,842,991 | 1,906,973 | 1,823,192 | 1,856,361 | +30,812 |
| AOV (₹) | 574.48 | 575.45 | 572.78 | 573.89 | −0.14 |
| Restaurants delivering | 120 | 120 | 120 | 120 | 0 |
| Sessions | 18,852 | 19,562 | 18,710 | 19,023 | +397 |

Multiply the unrounded weekly differences by 28 city-weeks. Divide estimated additional GMV by actual click charges in that window. The intervals use one change per city and a two-sample Welch t calculation with fixed spend. They allow for variation across cities without treating every order as independent. Both losses and gains are compatible with the data. With only four versus five cities, the intervals depend heavily on independent city changes and cannot capture systematic differences in trends.

![Weekly GMV and orders](rollout_trends.png)

**Reliability is limited.** Starting levels, ratings (3.98 vs 4.00) and item prices (₹326 vs ₹323) were similar. But early cities already gained about ₹5,338 more GMV and 7.95 more deliveries per city each week before launch. A false launch comparing weeks 1–3 with 5–7 produces a ₹28,938 gap, almost the observed ₹30,812. Extending the uncertain baseline trend gives −0.20×. Using four weeks on each side reduces the weekly difference to ₹2,166. Using proportional growth gives +₹852,645 over seven weeks. These results do not establish a positive effect.

Weekly rain rose from about 1 mm to 51 mm early and 50 mm later. Rath Yatra was flagged June 27 in Ahmedabad and Kolkata. Omitting that week gives +₹32,208 per city-week. Common dates help with national seasonality, but local shocks, traffic growth and nonrandom rollout remain plausible explanations. A randomized holdout would give a firmer estimate.

## 2 · Where did GMV fall?

Study week 1 starts April 6 in IST. These Monday–Sunday weeks match Kolkata’s six-month minimum. ISO week 21 falls in May and describes a different comparison.

| City | Aug 17–23 (₹) | Aug 24–30 (₹) | Change (₹) |
|---|---:|---:|---:|
| Kolkata | 1,895,020 | 1,498,844 | −396,176 |
| Bengaluru | 1,940,365 | 1,866,430 | −73,935 |
| Hyderabad | 1,747,256 | 1,718,726 | −28,530 |
| Chennai | 1,966,286 | 1,967,296 | +1,010 |
| Delhi | 1,968,016 | 2,041,622 | +73,606 |
| Ahmedabad | 1,964,706 | 2,043,020 | +78,314 |
| Jaipur | 2,172,684 | 2,268,173 | +95,489 |
| Mumbai | 1,663,036 | 1,825,199 | +162,163 |
| Pune | 1,932,017 | 2,134,812 | +202,795 |
| **India** | **17,249,386** | **17,364,122** | **+114,736 (+0.67%)** |

The other eight cities together gained ₹510,912. Kolkata fell **20.91%**. Across India, traffic added ₹457,788, conversion subtracted ₹371,524 and AOV added ₹28,473. Rounded contributions may differ by ₹1.

![City and factor contributions](week21_bridge.png)

### Kolkata’s GMV breakdown

Use app sessions × deliveries per session × delivered GMV per delivery. No session identifier links individual visits to orders, so this is an aggregate rate. To share interactions fairly, change one factor at a time and average its contribution over all six possible sequences.

| Factor | Week 20 | Week 21 | GMV contribution |
|---|---:|---:|---:|
| Sessions | 19,664 | 19,382 | −₹24,474 |
| Deliveries per session | 17.01% | 13.95% | −₹334,263 |
| AOV | ₹566.69 | ₹554.31 | −₹37,439 |

Conversion explains **84.4%** of the loss. Deliveries fell from 3,344 to 2,704. Attempts fell by only 38, cancellations rose by 7 and failures rose by 595. These reconcile to 640 fewer deliveries. Within conversion, payment failure share contributes −₹335,651, cancellation share −₹4,711 and attempts per session +₹6,099. These replace the conversion row above and are not separate losses.

### Evidence behind the payment diagnosis

- **Observed.** Payment failures jumped from 53 of 3,523 attempts (1.50%) to 648 of 3,485 (18.59%). On August 24–29, Android 7.4.0 failed on **606 of 940 UPI attempts (64.47%)** versus 4 of 323 (1.24%) on 7.3.5 in the same city and dates. Other methods on 7.4.0 had 12 failures in 434 attempts (2.76%). On August 30, 7.4.1 had 5 failures in 260 UPI attempts (1.92%).
- **Breadth.** Failed 7.4.0 UPI attempts touched 117 restaurants. All 120 still delivered, 88 lost GMV and all eight cuisines fell. Pizza lost ₹113,352. Kol Pizza Kitchen 55 lost ₹29,952, followed by Kitchen 76 (₹20,987) and Kitchen 73 (₹17,961). The five largest declines totaled ₹98,037. Android lost ₹323,365 and UPI lost ₹361,891. These slices overlap.
- **Other explanations.** Rain rose from 90.8 to 240.7 mm. No Kolkata festival was flagged. Traffic declined only 1.43%. Weather may matter, but the failure concentration within the same city and dates points more strongly to a checkout issue. Hours, closures and a complete holiday calendar are unavailable.
- **Recovery.** In week 22, 56 of 3,419 attempts failed (1.64%). Conversion reached 16.98% despite fewer sessions. GMV rebounded to ₹1,838,659, recovering 85.8% of the drop. It stayed below week 20 through week 26.
- **Unconfirmed.** The data suggests a version-specific UPI incident. It cannot distinguish a client defect, routing change, payment provider outage or logging error. Check deployment and payment error logs for August 24–30. Retries and eventual purchases cannot be linked, so the decomposition is not a forecast of recoverable sales.

![GMV recovery and daily UPI failures](payment_recovery.png)

### Reproduction

Run [incrementality](../incrementality.ipynb) and [week 21](../week21_analysis.ipynb) from the project root or analysis directory with the existing Python environment. The notebooks read DuckDB without modifying it and regenerate [impact estimates](incrementality_results.csv), [city comparisons](week21_results.csv), segment tables and charts. Conversion and status rates are fractions in the city CSV. Change percentages are in percentage units.
