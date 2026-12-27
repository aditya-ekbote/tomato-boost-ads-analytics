# Tomato Boost data dictionary

The seven raw tables use the CSV filenames without extensions. Each field is VARCHAR, with blanks represented as NULL. Their clean counterparts keep the same field names. See the [quality summary](data_quality_summary.md) for counts and checks. The local build writes detailed profiles and examples to `database/data_quality_report.md`. Money uses DECIMAL(18,2) in INR. IDs and versions are text. Times use IST without timezone conversion. Keys are logical and tested at build time. Use schema-qualified names.

## Relationships

```mermaid
erDiagram
    cities ||--o{ restaurants : city
    cities ||--o{ calendar : city
    restaurants ||--o{ orders : restaurant_id
    restaurants ||--o{ campaigns : restaurant_id
    campaigns ||--o{ ad_clicks : campaign_id
    campaigns ||--o{ ad_impressions : campaign_id
    calendar ||--o{ sessions : city_date
    calendar ||--o{ orders : city_order_day
    campaigns ||--o{ campaign_day : campaign_id
    calendar ||--o{ campaign_day : city_date
    calendar ||--o| orders_city_day : city_date
```

## Clean dimensions and context

- **cities** uses unique city names from calendar as the key. launch_date is the documented city rollout date, June 1 for Bengaluru, Hyderabad, Pune and Chennai and July 27 for the rest in 2026. No standalone cities CSV exists.
- **restaurants** has one restaurant_id per merchant. name is the display name, city the canonical location, cuisine the food category, rating the recorded score, avg_item_price the average item price (INR assumed), and onboarded_at the onboarding date.
- **campaigns** has one campaign_id per campaign. restaurant_id identifies the advertiser. start_date and end_date bound the schedule. cpc_bid_inr is the bid per click, daily_budget_inr the stated daily allocation and objective the campaign goal. There is no separate budget file.
- **calendar** has one row per city and date. rain_mm records daily rainfall, is_festival indicates a festival and festival_name gives its name when applicable.

## Clean activity

- **orders** has one order_id per attempt. restaurant_id identifies the merchant, customer_id the customer when known, city the normalized location and order_ts the event time. platform and app_version identify the client. payment_method records the payment channel. items_value_inr, delivery_fee_inr and discount_inr record item value, fee and discount separately. status records delivered, cancelled or payment_failed.
- **ad_clicks** has one click_id per event. campaign_id and restaurant_id identify the campaign and its owner. customer_id identifies the clicker, click_ts the event time, cost_inr the recorded charge and platform the client.
- **ad_impressions** has one row per campaign_id and date. impressions counts served ads and viewable_impressions counts the viewable subset.
- **sessions** has one row per city, date, platform and app_version. sessions counts visits in that segment. There are no individual session IDs.

## Analysis tables and safe joins

- **analysis.campaign_day** has one row per observed campaign_id and date. restaurant_id and city come from campaign ownership. clicks and spend_inr are aggregated before the full join to impressions and viewable_impressions. daily_budget_inr repeats the schedule allocation on observed days. in_schedule and post_launch flag inclusive schedule membership and dates on or after launch. Missing sides stay NULL. Days with neither source are absent.
- **analysis.orders_city_day** has one row per observed city and date. attempts includes every clean order. delivered, cancelled and payment_failed are status counts. delivered_items_inr is the sum of delivered item values only.

For city comparisons, first sum campaign_day and sessions separately by city and date. Join those aggregates and orders_city_day individually to calendar on both keys. Never repeat day totals across individual clicks, orders or traffic segments. Derive order and click dates from IST timestamps. Customer and restaurant IDs are candidate matching fields only. See [attribution limits](metric_definitions.md).

## Dimensional views in mart

All names below are prefixed with `mart.`. Names and types inherited from clean and analysis use the definitions above. Keys are logical and checked during builds. See the [relationship diagram](../docs/data_model.md).

| View | Grain and unique key | Source and interpretation |
|---|---|---|
| dim_city | One market per city | clean.cities including documented launch_date |
| dim_restaurant | One merchant per restaurant_id | clean.restaurants with city FK |
| dim_campaign | One campaign per campaign_id | clean.campaigns with restaurant_id FK |
| dim_date | One date per IST day | Distinct calendar dates. monday starts the week, iso_week uses ISO numbering, study_week starts at 1 on 6 April 2026 |
| dim_city_day | One city and date | clean.calendar with local rain and festival context. Both fields are needed to look up local conditions |
| fct_order | One attempt per order_id | clean.orders plus date from order_ts and gmv_inr equal to delivered item value or zero |
| fct_click | One charge per click_id | clean.ad_clicks plus date from click_ts and city from the restaurant |
| fct_impression | One observed campaign_id and date | clean.ad_impressions plus restaurant_id from campaign and city from restaurant |
| fct_session | One city, date, platform and app_version | clean.sessions. No individual visitor or restaurant link |
| bridge_credit | One matched order_id, linked to one click_id | Both are foreign keys. Click IDs can repeat. Skip ambiguous ties and unmatched attempts |
| fct_campaign_day | One observed campaign_id and date | analysis.campaign_day plus attributed_orders, converted_clicks (distinct receiving credit) and attributed_inr (delivered items), all on the click date. Zero credits means no eligible matches |

Use the same restaurant and campaign ownership when joining. Lookup rainfall by city and date. Sum charges from clicks before joining to order-level credit, or use fct_campaign_day. There is no customer dimension or direct order-to-campaign source key.
