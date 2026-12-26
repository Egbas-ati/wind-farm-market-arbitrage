# Power BI data model

## Tables and grains
- `fact_half_hourly`: one row per strategy × settlement period.
- `fact_daily_kpi`: one row per strategy × date.
- `dim_strategy`: one row per strategy; flag identifies perfect-foresight benchmark.
- `dim_date`: one row per calendar date.
- `dim_asset`: wind farm and battery reference rows.
- `strategy_kpis`: optional summary table for validation, not a substitute for measures.

## Relationships
- `dim_strategy[strategy]` 1 → many `fact_half_hourly[strategy]`
- `dim_strategy[strategy]` 1 → many `fact_daily_kpi[strategy]`
- `dim_date[date]` 1 → many `fact_daily_kpi[date]`
- Keep `dim_asset` disconnected/reference unless an asset key is added to facts.

Use single-direction filters from dimensions to facts. Mark `dim_date` as the date table after converting `date` to Date type.
