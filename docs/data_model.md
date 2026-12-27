# Tomato Boost dimensional model

![Fact grains and lookup keys](data_model.svg)

The DuckDB `mart` schema is a collection of stars with shared dimensions. The original clean tables supply natural keys. Keys are enforced by [validation](../database/model_checks.py) at installation and rebuild time. Views store no extra fact rows.

```mermaid
erDiagram
    dim_city ||--o{ dim_restaurant : city
    dim_restaurant ||--o{ dim_campaign : restaurant_id
    dim_city ||--o{ dim_city_day : city
    dim_date ||--o{ dim_city_day : date
    dim_city_day ||--o{ fct_order : city_date
    dim_city_day ||--o{ fct_click : city_date
    dim_city_day ||--o{ fct_session : city_date
    dim_city_day ||--o{ fct_impression : city_date
    dim_city_day ||--o{ fct_campaign_day : city_date
    dim_restaurant ||--o{ fct_order : restaurant_id
    dim_restaurant ||--o{ fct_click : restaurant_id
    dim_restaurant ||--o{ fct_impression : restaurant_id
    dim_restaurant ||--o{ fct_campaign_day : restaurant_id
    dim_campaign ||--o{ fct_click : campaign_id
    dim_campaign ||--o{ fct_impression : campaign_id
    dim_campaign ||--o{ fct_campaign_day : campaign_id
    fct_order ||--o| bridge_credit : order_id
    fct_click ||--o{ bridge_credit : click_id
    dim_city { string city PK }
    dim_date { date date PK }
    dim_city_day {
        string city PK,FK
        date date PK,FK
    }
    dim_restaurant {
        string restaurant_id PK
        string city FK
    }
    dim_campaign {
        string campaign_id PK
        string restaurant_id FK
    }
    fct_order {
        string order_id PK
        string restaurant_id FK
        date date FK
        string city FK
    }
    fct_click {
        string click_id PK
        string campaign_id FK
        string restaurant_id FK
        date date FK
        string city FK
    }
    fct_impression {
        string campaign_id PK,FK
        date date PK,FK
    }
    fct_campaign_day {
        string campaign_id PK,FK
        date date PK,FK
    }
    fct_session {
        string city PK,FK
        date date PK,FK
        string platform PK
        string app_version PK
    }
    bridge_credit {
        string order_id PK,FK
        string click_id FK
    }
```

## Choosing a grain

Use one order attempt for GMV, one click for charges, one campaign-day for exposure and one city-day-platform-version for sessions. For city-day reporting, aggregate each fact separately before joining on city and date. The daily campaign fact is a convenience aggregate. It counts credits by click date. A delivery can fall on another date.

For example, compute cuisine conversion without repeating spend or averaging percentages.

```sql
SELECT cuisine, sum(spend_inr) AS spend,
       100.0 * sum(attributed_orders) / nullif(sum(clicks),0) AS conversion_pct
FROM mart.fct_campaign_day JOIN mart.dim_restaurant USING (restaurant_id)
GROUP BY cuisine ORDER BY conversion_pct DESC;
```

[Field dictionary](../database/data_dictionary.md) · [Lineage](data_lineage.md) · [SQL audit](../reports/sql_validation_report.md)
