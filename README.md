# UK Wind Farm & Electricity Market Arbitrage Simulator

A purpose-driven portfolio project simulating a **100 MW UK offshore wind farm** with an optional **20 MW / 40 MWh co-located battery**, half-hourly wholesale prices, capture-price analysis, simplified CfD revenue, forecast-error/imbalance exposure, curtailment and battery arbitrage/value stacking.

Built by **Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer** for UK graduate roles in offshore wind, renewable asset management, energy trading/analytics, flexibility, battery storage and power markets.

![Illustrative offshore wind farm and coastal battery site](assets/wind_farm_market_hero.svg)

*Photorealistic illustrative render embedded for GitHub display; the downloadable package also includes the 2048×1152 HD JPG. It is not a photograph of a real site.*


**▶ Watch the narrated HD project presentation — professional audio explains the engineering work, methods and headline results.**

https://github.com/user-attachments/assets/4e8df9c3-d394-4f9c-a01f-74fd89721582








![Animated wind, battery and market energy flow](assets/market_energy_flow_animated.svg)

> **Data honesty:** the bundled 30-day wind, forecast and price series are synthetic and deterministic, calibrated to plausible GB ranges. A small real sample fetched from official Elexon/NESO APIs is stored separately in `sample_data/real_api/` with provenance. This is not live trading, financial advice or settlement-grade CfD/imbalance modelling.

## Business questions

- What capture price does the wind farm achieve versus baseload?
- How much value does a co-located battery add after efficiency and degradation?
- Is price arbitrage, curtailment capture or forecast-error mitigation the best battery use?
- How large is the gap between realistic rule-based dispatch and a perfect-foresight upper bound?
- How do CfD support, negative prices, export limits and forecast error change revenue?
- Which sensitivities matter most: wind output, price spread, battery duration, RTE, strike price or curtailment?

## Skills demonstrated for UK graduate roles

| Role area | Evidence |
|---|---|
| Offshore wind / asset management | Power curve, wake/electrical losses, availability, capacity factor, curtailment |
| Energy trading / power markets | Market Index price, capture price/rate, negative prices, imbalance exposure, arbitrage spread |
| Flexibility / battery storage | SOC/power/efficiency/degradation constraints, value stacking, perfect-foresight benchmark |
| Renewable commercial analysis | Merchant vs CfD revenue, sensitivity, Monte Carlo scenario bands |
| SQL analytics | Star schema, indexes, KPI views, 15 analyst queries with CTEs/window functions/ranking |
| Power BI | CSV star schema, relationships, 30+ DAX measures, theme, six-page dashboard blueprint |
| Python data engineering | Deterministic simulation, API clients/parsers, ETL to SQLite, QA checks, Streamlit/Plotly, PDF/Excel reports |

## Architecture

```mermaid
flowchart LR
    A[Synthetic wind + price generator] --> B[EMS / trading strategies]
    R[Elexon / NESO real API samples] -. calibration + provenance .-> A
    B --> C[(SQLite star schema)]
    C --> D[SQL analyst queries]
    C --> E[Streamlit dashboard]
    C --> F[Power BI CSV + DAX model]
    B --> G[PDF / Excel reports]
```

## Default scenario

- 100 MW offshore wind: 20 × 5 MW representative turbines
- 20 MW / 40 MWh battery, 10–90% SOC, 88% round-trip efficiency
- 80 MW export limit, 30 days at half-hourly resolution
- Simplified CfD strike input: £82/MWh in current-price screening terms
- Degradation cost: £12/MWh throughput

| Strategy | Net revenue £ | Incremental vs merchant £ | Curtailed MWh |
|---|---:|---:|---:|
| Merchant wind only | 1,986,301 | 0 | 977 |
| CfD-supported wind | 2,412,543 | 426,241 | 977 |
| Wind + battery price arbitrage | 2,035,002 | 48,701 | 868 |
| Wind + battery curtailment capture | 2,030,838 | 44,537 | 718 |
| Wind + battery forecast-error mitigation | 1,982,349 | -3,953 | 909 |
| Combined optimisation / value stacking | 2,031,999 | 45,698 | 843 |
| Perfect-foresight upper bound (not tradable) | 2,081,701 | 95,400 | 638 |

![Default strategy results](assets/default_strategy_results.svg)

### Key findings

1. Generation is **34,996 MWh** over 30 days, a **48.6% capacity factor**, with **96.9%** mean availability.
2. Wind capture price is **£56.64/MWh** versus **£66.15/MWh** baseload, an **85.6% capture rate** — the cannibalisation effect of generating more when prices are lower.
3. Price arbitrage is the best realistic battery strategy in this synthetic case, adding **£48,701**. Combined value stacking adds **£45,698** and reduces curtailment more than arbitrage.
4. Naive forecast-error mitigation destroys **£3,953** of value: chasing imbalance direction without a price guard can cycle the battery at poor spreads. This is a useful trading/EMS lesson, not hidden.
5. Perfect foresight adds **£95,400**, roughly double realistic dispatch. It is an upper bound using future prices/wind, not achievable performance.
6. Forecast MAE is **7.03 MW**, RMSE **10.00 MW**, bias **+0.41 MW**. There are **99 negative-price periods** and **3,956 MWh** of wind export in negative-price periods.
7. CfD support adds **£426,241** under the simplified £82/MWh strike/reference-price model. AR6 offshore-wind clearing prices were £58.87/MWh for new projects in **2012 prices**, so they must not be compared directly with current-price inputs without indexation.

## Real data and provenance

Full register: [`docs/data_sources.md`](docs/data_sources.md). It records publisher, URL, access date (2026-12-26), dataset/value, geography/period, licence notes and classification for Elexon BMRS, NESO wind forecasts, NESO Carbon Intensity, DESNZ conversion factors and CfD AR6 context.

A real API sample was successfully fetched:

- Elexon APXMIDP Market Index Data for 2026-12-20
- Elexon system prices for 2026-12-20
- NESO day-ahead wind forecast resource catalogue and sample records
- NESO Carbon Intensity current half hour at retrieval

See `sample_data/real_api/provenance.json`. The default simulation remains synthetic so strategies can be compared deterministically over a controlled 30-day period.

## Run the dashboard

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Run example, ETL, Power BI export and tests

```bash
python examples/run_example.py
python examples/etl_to_sqlite.py
python examples/export_powerbi.py
python examples/fetch_real_api_sample.py   # optional; requires network
python -m unittest discover -s tests -v
```

24 automated tests cover the power curve, energy balance, SOC/export constraints, capture price, CfD negative-price suspension, imbalance identity, forecast metrics, perfect-foresight bound, SQL schema/views/queries, API parsers and report generation.

## SQL

- `sql/schema.sql` — dimensions, half-hourly/daily facts, indexes and KPI views
- `sql/queries.sql` — 15 named analyst queries: capture price, revenue stack, negative prices, curtailment, forecast error, arbitrage spread, rolling spread, ranking, imbalance, cycles, export utilisation and SOC audit
- SQLite locally; portability notes included for PostgreSQL/SQL Server

## Power BI

No `.pbix` is claimed. The `powerbi/` folder provides a buildable Power BI pack:

- star-schema CSVs in `sample_data/powerbi/`
- relationships and grains in `powerbi/data_model.md`
- 30+ measures in `powerbi/dax_measures.dax`
- theme in `powerbi/theme.json`
- six-page blueprint in `powerbi/dashboard_blueprint.md`

![Power BI dashboard blueprint](assets/powerbi_dashboard_blueprint.svg)

## Project structure

```text
app.py                         Streamlit dashboard + SQL explorer
src/wind_market/
  config.py                    site/market assumptions
  simulation.py                synthetic series + strategy dispatch
  optimiser.py                 perfect-foresight DP upper bound
  analytics.py                 KPIs, sensitivity, Monte Carlo
  database.py                  SQLite ETL, QA, named-query runner
  data_sources.py              Elexon/NESO/carbon API clients and parsers
  reporting.py                 PDF/Excel sample reports
  visualisation.py             Plotly charts
sql/                           schema + analyst queries
powerbi/                       DAX, model, theme, dashboard blueprint
sample_data/                   synthetic outputs + real API sample
docs/                          methodology, data dictionary, data sources
tests/                         24 automated tests
```

## Limitations and safety

This is a portfolio screening model. It is not connected to a wind farm, battery, trading venue or settlement system and must not be used for live trading or investment decisions. CfD, imbalance, Balancing Mechanism, ancillary-service, network-charge and battery-metering rules are simplified. Rule-based dispatch uses within-sample price quantiles as a screening proxy for a price forecast. Perfect foresight is deliberately unattainable. Replace synthetic series with licensed/site data and validate against settlement statements before commercial use.

## Author

Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer

## Licence

MIT
