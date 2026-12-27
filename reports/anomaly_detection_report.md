# End-of-day anomaly replay

## Independent validation

The detector uses no fixed incident city, app version or incident calendar. Comparing its output with the known Kolkata case beginning August 24 gives a city GMV detection delay of 1 day(s), city payment failure delay of 0 day(s) and payment cell delay of 0 day(s). The strongest disjoint cell by excess failures was android / 7.4.0 / UPI with 606 failures in 940 attempts. Peak city failure rate was 25.47%. The first subsequent city reading below threshold was 2026-08-30 at 1.54% versus 1.29% expected. This supports recovery of the rate. Logs are needed to diagnose the technical cause.

Default thresholds yield 1501 alert-days, 668 consecutive repeats and 1408 scheduled campaign overruns. 1448 are outside the labelled city-week, an unreviewed pool that includes valid operational breaches. Counts at thresholds 2.5, 3, 3.5 and 4 were 1652, 1501, 1136, 866. Small budget breaches dominate volume. Filter them separately or increase the warning threshold. No full incident labels exist to estimate precision or recall.

## Rules

Use the median of up to six prior qualifying same weekdays, requiring four nonmissing readings among the previous six observations. Exclude the present date. Dispersion is the greater of 1.4826 MAD and a relative floor (city GMV 5.5%, AOV 3.5%, spend and checkout rates 10%, segment GMV 12%, remaining series 5%). Percentages also use a binomial noise floor with variance multiplied by 1.25. Click attribution allows multiple deliveries, so the proportion approximation is heuristic. Trigger on declines in GMV, orders, sessions, conversion, AOV, spend, CTR or credited orders per click, and increases in failed or cancelled shares. Credit waits one day for matching. Missing observations and zero denominators do not trigger alerts.

Require 100 city attempts or deliveries for order metrics, 500 sessions, 1,000 ad impressions or 150 clicks as appropriate. Segment GMV requires 40 cuisine or 15 restaurant attempts. For each city and date, compare platform × version × method to all remaining attempts in that city with a half-count correction. Require 40 cell attempts, 100 peers, six failures and four percentage points excess. This supports new releases. Any scheduled positive-cap breach scores 3 plus 10 times relative overrun. This is a policy score. Default warning is 3 and critical is 5. IDs are unique per date, city, metric and segment. Repeats on adjacent dates remain visible.

## Triage

City diagnostics compare sessions, deliveries per session, AOV, cancellations and payment failures with historical baselines. Payment cells rank observed failures minus attempts times historical city failure rate. Review restaurant coverage within each cell. Do not add overlapping restaurant counts, parent alerts or multiple metric impacts. Impact is a deviation in native units or excess events for rates, not proven lost revenue. No notifications are sent.
