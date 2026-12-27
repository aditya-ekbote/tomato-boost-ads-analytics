# Architecture and trust boundaries

```mermaid
flowchart TD
    Source[Seven private CSVs] --> Builder[Validated offline build]
    Builder --> Snapshot[(Versioned DuckDB)]
    Snapshot --> SQL[15 SQL files and independent checks]
    Snapshot --> Study[Rollout and week 21 studies]
    Study --> Exports[Versioned study aggregates]
    Exports --> PDF[Executive PDF]
    Snapshot --> Intern[Internal Streamlit]
    Exports --> Intern
    Snapshot --> Restricted[Fixed restaurant query]
    Restricted --> Demo[Restaurant Streamlit]
    Intern --> API[FastAPI]
    API --> Plan[Local rules and optional structured Gemini plan]
    YAML[Approved YAML] --> Plan
    Plan --> Guard[Compiler and SQL validation]
    Guard --> Snapshot
    API --> UI[Result data and chart specification]
    UI --> Intern
```

The offline writer checks seven imports before replacing the local file. Online processes open DuckDB read-only. Raw text, typed clean entities, purpose-built aggregates and dimensional views have distinct roles. See the [model](data_model.md) and [lineage](data_lineage.md). Keep the study exports synchronized with the database snapshot. The PDF builder consumes the checked exports.

The internal app reads scoped daily facts and makes server-side analyst requests. Only the API process needs provider credentials. An unfamiliar question may leave the machine when hosted planning is enabled. Customer rows and query results are excluded from the model prompt. DuckDB has external access disabled. Each analytical answer is bounded by a 20-row wrapper and a database interrupt timer.

The restaurant process selects the demo identity on the server, filters before attribution ranking, filters the returned data again and validates the result's restaurant IDs. Cached frames include role, restaurant ID and database revision in their keys. The demo has no internal navigation or analyst controls. The shared local database and unauthenticated internal ports remain unsuitable for untrusted access. See the [deployment plan](deployment_plan.md).
