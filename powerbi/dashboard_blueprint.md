# Six-page Power BI dashboard blueprint

1. **Executive** — KPI cards (generation, capture price/rate, net revenue, incremental value, curtailment), strategy bar chart, revenue waterfall.
2. **Wind Performance** — forecast vs actual line chart, capacity factor, availability, generation heatmap by date/settlement period.
3. **Market Prices & Capture** — price duration curve, capture vs baseload, negative-price periods/MWh, price-bucket table.
4. **Battery Arbitrage** — charge/discharge, SOC, weighted charge/discharge prices, spread captured, cycles and degradation cost.
5. **Forecast & Imbalance** — MAE/RMSE/bias, error scatter, long/short imbalance revenue, worst forecast periods.
6. **Curtailment & Carbon** — curtailed/avoided MWh, export-limit utilisation, carbon avoided with DESNZ-factor caveat, strategy comparison.

Global slicers: strategy, date, settlement period. Exclude or clearly flag `perfect_foresight` as a non-tradable upper bound.
