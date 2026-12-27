# Source to application lineage

```mermaid
flowchart TD
    A["Seven original CSVs"] -->|SHA-256 comparison| B["data/raw copies"]
    B --> C["raw · all text"]
    C -->|type checks and reconciliation| D["clean · seven sources and cities"]
    R["README rollout dates"] --> D
    D --> E["analysis · orders_city_day and campaign_day"]
    D --> F["mart · five dimensions and four base facts"]
    D --> G["mart.bridge_credit · ASOF matching"]
    E --> H["mart.fct_campaign_day"]
    G --> H
    D --> I["15 saved SQL files"]
    E --> I
    I --> J["Answer table and sensitivity checks"]
    F --> K["Independent SQL checks"]
    H --> K
    K -->|compare all cells| J
    D --> L["Dashboard queries"]
    E --> L
    I -->|Q6 ranked credit logic| L
    L --> M["Internal and scoped restaurant views"]
    E --> N["Day 3 studies and impact SQL"]
    D --> N
    N --> L
    O["Metric decisions and metrics.yml"] --> P["Analyst planner and SQL validation"]
    I --> P
    N --> P
    P -->|read only| Q["Approved clean and analysis sources"]
    Q --> S["POST /api/ask"]
    S --> T["Internal analyst panel"]
```

The app keeps its established read paths and table allowlist. The mart provides an additional query surface and independent validation. Dashboard and API matching use ranked clicks. The mart uses the most recent earlier timestamp with a tie check. The exact credited pairs must agree. See [model keys](data_model.md).
