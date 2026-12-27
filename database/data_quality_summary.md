# Data quality summary

Source rows and individual order IDs are omitted. The local build produces the full profiles.

## What changed

The supplied datasets folder contains seven CSVs and three Markdown files, with no ZIP. The build compares raw copies with the supplied CSVs by SHA-256 when present. Counts and examples in this narrative describe the supplied snapshot.

- Orders have 813,135 rows and 811,935 IDs. The 1,200 repeated IDs occur twice each. Of those, 1,195 pairs agree on every field. Two pairs agree after city normalization. For the remaining three pairs, the sole difference is a missing customer ID. Use the known ID within each pair. Collapse only identical normalized records. Any remaining key conflict stops the build.
- Verified 369 raw city aliases against the restaurant with the same ID. Bangalore → Bengaluru (86), Bombay → Mumbai (81), Calcutta → Kolkata (100), New Delhi → Delhi (102). No fuzzy matching.
- Of 400 raw missing customer IDs, 397 remain after reconciliation, including 382 delivered orders. Keep these in totals and exclude them from customer matching. The 1,618 blank festival names all correspond to non-festival days. Preserve NULLs.
- Keep all 766,975 delivered, 32,060 cancelled and 12,900 payment-failed attempts. No other file needed deduplication. Preserve case, leading zeros, app versions and IST wall times. Use fixed-point amounts without rounding source values. The reported ranges include extremes, with no trimming or imputation.

## Exceptions to investigate

- The export includes 271 campaign days up to three days before start, with 15,400 served impressions, 368 clicks and INR 3,560.54 charged. These include 25 days before city launch (36 clicks, INR 337.97). Confirm whether this was testing, early delivery or a date issue. Use the schedule and launch flags for sensitivity checks and avoid assuming a completely unexposed pre-period.
- Recorded charges total INR 7,774,394.02. No click exceeds its bid, yet 1,408 campaign days exceed the stated daily budget by INR 69,087.83 in aggregate, with a maximum of 1.81 times budget. Verify budget changes, cap rules and billing adjustments. No history or invoices are supplied. Do not cap observed spend.
- No customer master or direct conversion key exists. Matching depends on a policy choice. Neither the 3x claim nor a cause for the week 21 drop is established by these checks. See [metric definitions](metric_definitions.md).

## Raw inventory

1,656,881 source rows. Exact repeats count excess rows. Repeated keys count groups.

| CSV | Rows | Columns | Exact repeats | Repeated keys | Key |
| --- | --- | --- | --- | --- | --- |
| restaurants.csv | 1080 | 7 | 0 | 0 | restaurant_id |
| campaigns.csv | 411 | 7 | 0 | 0 | campaign_id |
| calendar.csv | 1638 | 5 | 0 | 0 | city,date |
| sessions.csv | 4920 | 5 | 0 | 0 | city,date,platform,app_version |
| ad_impressions.csv | 30821 | 4 | 0 | 0 | campaign_id,date |
| ad_clicks.csv | 804876 | 7 | 0 | 0 | click_id |
| orders.csv | 813135 | 12 | 1195 | 1200 | order_id |

## Published tables

| Table | Rows |
| --- | --- |
| analysis.campaign_day | 30821 |
| analysis.orders_city_day | 1638 |
| clean.ad_clicks | 804876 |
| clean.ad_impressions | 30821 |
| clean.calendar | 1638 |
| clean.campaigns | 411 |
| clean.cities | 9 |
| clean.orders | 811935 |
| clean.restaurants | 1080 |
| clean.sessions | 4920 |
| mart.bridge_credit | 42176 |
| mart.dim_campaign | 411 |
| mart.dim_city | 9 |
| mart.dim_city_day | 1638 |
| mart.dim_date | 182 |
| mart.dim_restaurant | 1080 |
| mart.fct_campaign_day | 30821 |
| mart.fct_click | 804876 |
| mart.fct_impression | 30821 |
| mart.fct_order | 811935 |
| mart.fct_session | 4920 |

## Automated checks

Counts are exceptions. Review rows are retained. Other exceptions stop publication.

| Test | Count | Result |
| --- | --- | --- |
| restaurants missing key | 0 | Pass |
| restaurants duplicate key groups | 0 | Pass |
| campaigns missing key | 0 | Pass |
| campaigns duplicate key groups | 0 | Pass |
| calendar missing key | 0 | Pass |
| calendar duplicate key groups | 0 | Pass |
| sessions missing key | 0 | Pass |
| sessions duplicate key groups | 0 | Pass |
| ad_impressions missing key | 0 | Pass |
| ad_impressions duplicate key groups | 0 | Pass |
| ad_clicks missing key | 0 | Pass |
| ad_clicks duplicate key groups | 0 | Pass |
| orders missing key | 0 | Pass |
| orders duplicate key groups | 0 | Pass |
| cities missing key | 0 | Pass |
| cities duplicate key groups | 0 | Pass |
| Unknown restaurant on orders or city mismatch | 0 | Pass |
| Unknown campaign restaurant | 0 | Pass |
| Click campaign or restaurant mismatch | 0 | Pass |
| Unknown impression campaign | 0 | Pass |
| Restaurant without city | 0 | Pass |
| Orders without calendar day | 0 | Pass |
| Sessions without calendar day | 0 | Pass |
| Ad days without calendar day | 0 | Pass |
| Missing city-days in six months | 0 | Pass |
| Outside calendar range | 0 | Pass |
| Unexpected city count | 0 | Pass |
| Invalid status | 0 | Pass |
| Nonpositive items, negative fee or discount, discount above items | 0 | Pass |
| Nonpositive click cost | 0 | Pass |
| Invalid schedule, bid or budget | 0 | Pass |
| Campaign before launch or onboarding | 0 | Pass |
| Order before onboarding | 0 | Pass |
| Invalid rating (assumed 0–5) or nonpositive price | 0 | Pass |
| Negative sessions | 0 | Pass |
| Negative impressions or viewable above served | 0 | Pass |
| Rain negative or festival flag/name mismatch | 0 | Pass |
| Duplicate campaign days | 0 | Pass |
| Duplicate order city-days | 0 | Pass |
| Lost or added order IDs | 0 | Pass |
| Order rollup attempts or delivered value mismatch | 0 | Pass |
| Click, spend or impression rollup mismatch | 0 | Pass |
| Missing customer after deduplication | 397 | Review |
| Delivered without customer | 382 | Review |
| Orders without matching traffic segment | 0 | Pass |
| Clicks above bid | 0 | Pass |
| Campaign days above daily budget | 1408 | Review |
| Campaign days with no click rows | 0 | Pass |
| Campaign days without impression row | 0 | Pass |
| Campaign days with clicks above served | 0 | Pass |
| Campaign days outside schedule | 271 | Review |
| Clicks outside schedule | 368 | Review |
| Campaign days before city launch | 25 | Review |
| Clicks before city launch | 36 | Review |
| raw.restaurants count drift | 0 | Pass |
| raw.restaurants missing required fields | 0 | Pass |
| raw.campaigns count drift | 0 | Pass |
| raw.campaigns missing required fields | 0 | Pass |
| raw.calendar count drift | 0 | Pass |
| raw.calendar missing required fields | 0 | Pass |
| raw.sessions count drift | 0 | Pass |
| raw.sessions missing required fields | 0 | Pass |
| raw.ad_clicks count drift | 0 | Pass |
| raw.ad_clicks missing required fields | 0 | Pass |
| raw.ad_impressions count drift | 0 | Pass |
| raw.ad_impressions missing required fields | 0 | Pass |
| raw.orders count drift | 0 | Pass |
| raw.orders missing required fields | 0 | Pass |
| clean.orders count drift | 0 | Pass |
| clean.orders missing required fields | 0 | Pass |
| clean.cities count drift | 0 | Pass |
| clean.cities missing required fields | 0 | Pass |
| analysis.orders_city_day count drift | 0 | Pass |
| analysis.campaign_day count drift | 0 | Pass |
| mart.dim_date count drift | 0 | Pass |
| mart.bridge_credit count drift | 0 | Pass |
| clean.restaurants count drift | 0 | Pass |
| clean.restaurants missing required fields | 0 | Pass |
| clean.campaigns count drift | 0 | Pass |
| clean.campaigns missing required fields | 0 | Pass |
| clean.calendar count drift | 0 | Pass |
| clean.calendar missing required fields | 0 | Pass |
| clean.sessions count drift | 0 | Pass |
| clean.sessions missing required fields | 0 | Pass |
| clean.ad_clicks count drift | 0 | Pass |
| clean.ad_clicks missing required fields | 0 | Pass |
| clean.ad_impressions count drift | 0 | Pass |
| clean.ad_impressions missing required fields | 0 | Pass |
| mart.dim_city null key | 0 | Pass |
| mart.dim_city duplicate keys | 0 | Pass |
| mart.dim_city grain mismatch | 0 | Pass |
| mart.dim_restaurant null key | 0 | Pass |
| mart.dim_restaurant duplicate keys | 0 | Pass |
| mart.dim_restaurant grain mismatch | 0 | Pass |
| mart.dim_campaign null key | 0 | Pass |
| mart.dim_campaign duplicate keys | 0 | Pass |
| mart.dim_campaign grain mismatch | 0 | Pass |
| mart.dim_city_day null key | 0 | Pass |
| mart.dim_city_day duplicate keys | 0 | Pass |
| mart.dim_city_day grain mismatch | 0 | Pass |
| mart.dim_date null key | 0 | Pass |
| mart.dim_date duplicate keys | 0 | Pass |
| mart.fct_order null key | 0 | Pass |
| mart.fct_order duplicate keys | 0 | Pass |
| mart.fct_order grain mismatch | 0 | Pass |
| mart.fct_order city-day FK | 0 | Pass |
| mart.fct_click null key | 0 | Pass |
| mart.fct_click duplicate keys | 0 | Pass |
| mart.fct_click grain mismatch | 0 | Pass |
| mart.fct_click city-day FK | 0 | Pass |
| mart.fct_impression null key | 0 | Pass |
| mart.fct_impression duplicate keys | 0 | Pass |
| mart.fct_impression grain mismatch | 0 | Pass |
| mart.fct_impression city-day FK | 0 | Pass |
| mart.fct_session null key | 0 | Pass |
| mart.fct_session duplicate keys | 0 | Pass |
| mart.fct_session grain mismatch | 0 | Pass |
| mart.fct_session city-day FK | 0 | Pass |
| mart.bridge_credit null key | 0 | Pass |
| mart.bridge_credit duplicate keys | 0 | Pass |
| mart.fct_campaign_day null key | 0 | Pass |
| mart.fct_campaign_day duplicate keys | 0 | Pass |
| mart.fct_campaign_day grain mismatch | 0 | Pass |
| mart.fct_campaign_day city-day FK | 0 | Pass |
| City-day date FK | 0 | Pass |
| Raw repeated order rows beyond first copy | 1200 | Review |
| City-day order totals | 0 | Pass |
| Campaign-day spend and impression reconciliation | 0 | Pass |
| Credit eligibility | 0 | Pass |
| Credit totals carried to campaign grain | 0 | Pass |
| Calendar coverage of scheduled campaign boundaries | 0 | Pass |
| Campaign daily owner | 0 | Pass |
| Q6 credit pairs differ | 0 | Pass |
