# Does making Boost available grow the market?

**The evidence does not establish positive lift.** The central estimate is 1,515 additional deliveries and ₹862,731 of additional gross merchandise value. A comparison entirely before launch produces almost as large a GMV difference. Use the rollout to design an experiment before tying pricing to a guaranteed return.

![Matched returns](charts/matched_returns.png)

## Comparison and scope

The outcome covers every restaurant in the four early markets from June 1 to July 19, 2026. The baseline is April 6 to May 24. All dates are IST. GMV counts delivered items before subtracting discounts and excludes fees. This measures merchandise value. It cannot establish platform profit.

| Availability | Cities and first observed ad dates | Eligible | Advertised in test |
|---|---|---:|---:|
| June 1 | Bengaluru Jun 1, Chennai May 30, Hyderabad Jun 1, Pune May 29 | 480 | 173 |
| July 27 | Ahmedabad Jul 25, Delhi Jul 24, Jaipur Jul 25, Kolkata Jul 25, Mumbai Jul 27 | 600 | 0 |

Remove May 25–31 and July 20–26 to keep full weeks free of early exposure in the baseline and controls. All nine cities have complete observation windows. Four merchant-weeks without orders are outside them. Later cities stop contributing before their first ad. This design estimates net market change associated with availability, including any diversion across restaurants within a city. The launch order was not randomized.

### Arithmetic and uncertainty

Average early-city deliveries rose by 106.25 per week versus 52.14 later. GMV rose ₹63,982 versus ₹33,170. Subtract the later change and multiply by 28 early city-weeks. Divide by the sum of actual click costs for these same markets and dates, ₹1,632,699.22.

| Measure | Estimate | Approximate 95% interval |
|---|---:|---:|
| Additional deliveries | 1,515 | −333 to 3,363 |
| Additional GMV | ₹862,731 | −₹542,600 to ₹2,268,062 |
| Incremental ROAS | 0.528× | −0.332× to 1.389× |

One change per city avoids treating repeated weeks as independent. Welch intervals allow unequal variances and assume independent cities with approximately normal changes. Spend is treated as fixed. These intervals describe variation under the model. They allow both a loss and a gain, and omit systematic bias from different underlying trends or spillovers.

Sales reports 3× without complete rules. The matched 24-hour proxy assigns ₹4,887,827 to the latest strictly earlier click by the same customer at the same restaurant, excluding ties. Its 2.994× return exceeds the estimated incremental return by 2.465×. This gap cannot identify diverted orders. For comparison, using all cities and all dates gives 3.124× attributed.

## Event study

![Weekly event study](charts/event_study.png)

For each week subtract each city's outcome in May 18–24 (relative week −2), then compare mean changes in the two groups. This is the balanced city and week fixed effects event study with a separate treatment interaction for each included week except the reference. The first treated week is 0. The baseline marker is fixed at zero by construction. Whiskers are pointwise 95% Welch intervals. The [coefficients](../analysis/results/event_study.csv) contain weekly group means and levels in rupees or deliveries.

Pre-launch GMV coefficients range from −₹34,278 to +₹12,975. The launch week estimate is +₹33,024. The next two weeks are negative. The largest post-launch gap, +₹80,025 at week +5, has an interval of −₹535 to +₹160,584. All individual post-launch GMV intervals include zero. All seven post-launch delivery intervals also include zero. At week +5 the estimate is +117.5 deliveries with an interval from −11.7 to +246.7.

## Are the cities comparable?

Baseline sessions averaged 18,852 versus 18,710 per city-week, AOV ₹574.48 versus ₹572.78, and merchant average item price ₹326.10 versus ₹322.91. Mean ratings were 3.98 and 4.00. The largest cuisine share difference was 2.21 percentage points for North Indian food. All 120 restaurants per city delivered each comparison week.

The early group was already gaining 7.95 more deliveries and ₹5,338 more GMV per city with each baseline week. Two-sided Welch slope tests give p=0.206 and p=0.378. The GMV slope interval spans −₹8,087 to +₹18,762 per week. Seven baseline weeks and nine cities cannot rule out trends large enough to explain the result. Similar levels do not establish parallel changes.

Among early-city buyers, deliveries rose from 35,794 to 38,609 and GMV rose ₹1,573,761. At the other 307 merchants deliveries rose from 54,052 to 54,212 and GMV rose ₹217,724. Buyers self-selected and had higher initial volumes per merchant. Rising nonbuyer totals can still mask slower growth due to displacement. Neither series identifies a direct buyer effect.

### Sensitivity per city-week

| Comparison | Deliveries | GMV |
|---|---:|---:|
| Main estimate and unadjusted two-way fixed effects | +54.1 | +₹30,812 |
| City and week effects plus rain and festival days | +63.5 | +₹35,510 |
| Last four baseline vs first four post weeks | +14.5 | +₹2,166 |
| Full baseline vs last three post weeks | +85.7 | +₹51,162 |
| False launch, weeks 1–3 vs 5–7 | +37.5 | +₹28,938 |
| False launch, weeks 1–2 vs 3–4 | +34.4 | +₹10,246 |
| Extend baseline slope across eight weeks | −9.5 | −₹11,891 |

The last-three-week delivery estimate has an unadjusted p=0.017. This exploratory window should be interpreted alongside the much smaller early effect. Proportional growth yields ₹852,645 total additional GMV. Omitting each city in turn leaves a range of +₹16,604 to +₹42,727 per city-week, with zero inside every GMV interval. Omitting the Rath Yatra week gives +₹32,208. Extending the noisy baseline slope implies −0.20×. This illustrates sensitivity to the counterfactual.

Weekly rainfall increased roughly 50 mm in both groups. Fixed effects absorb common calendar shocks and stable city differences. Adjustment uses external weather and festivals only. Traffic and AOV could change because of advertising, so conditioning on them could remove part of the effect. Five donor cities and seven baseline weeks leave little independent history to validate synthetic weights. We retained equal weighting and the full leave-one-out results.

Among all 126 allocations of four early labels, 28 yielded at least as large an absolute GMV gap and 16 did so for orders. The two-sided fractions are 0.222 and 0.127. This is a diagnostic under exchangeable labels. Actual launch selection may violate exchangeability. [Full sensitivity table](../analysis/results/robustness_results.csv) reports both outcomes. Slope rows measure change per additional week. Empty inference cells indicate point estimates only.

## Next experiment

1. Randomize sufficiently separated delivery zones within each city after matching on baseline demand, merchant density and prior growth. Fix eligibility before assignment. Offer Boost in treatment zones and preserve the organic experience in controls. Keep all assigned zones in the analysis regardless of take-up.
2. Use total delivered GMV per zone as the primary outcome and deliveries as the key secondary measure. Track nonadvertiser GMV, cancellations, payment failures, delivery time, discounts and merchant margins. Monitor cross-zone orders and shared budgets. Cluster adjacent zones together where routing or merchant coverage overlaps.
3. Plan four baseline weeks and at least eight experimental weeks spanning full weekday cycles, subject to a power calculation. Before launch choose the smallest worthwhile GMV lift and simulate assignment using historical zone-level variation, serial dependence and spillover assumptions. Target 80% power at two-sided 5% significance. This export lacks zones, so a defensible sample size requires additional data.
4. Pre-register the stopping date, exclusions and analysis. Estimate assignment effects on total GMV and spend with baseline adjustment and matched-block inference. Divide the GMV effect by the spend effect on the same scale. Report randomization uncertainty for both and avoid a ratio if spend differences are near zero. Test pricing or targeting variants only after confirming lift.

[Notebook](../analysis/incrementality.ipynb) · [Primary results](../analysis/results/incrementality_results.csv) · [Merchant split](../analysis/results/advertiser_split.csv)

