# Data dictionary

| Field | Unit | Meaning |
|---|---:|---|
| timestamp | Europe/London | Settlement-period start |
| wind_speed_ms / forecast_wind_speed_ms | m/s | Synthetic actual/forecast hub-height proxy |
| actual_wind_mw / forecast_wind_mw | MW | Net farm output after losses/availability |
| market_index_price_gbp_mwh | £/MWh | Synthetic wholesale reference price |
| system_price_gbp_mwh | £/MWh | Synthetic imbalance/system price proxy |
| charge_mw / discharge_mw | MW | Battery charge/discharge power |
| charge_from_curtailment_mw | MW | Portion of charging supplied by otherwise-curtailed wind |
| soc_mwh / soc_pct | MWh / % | End-of-period battery state of charge |
| wind_export_mw | MW | Wind export before battery netting, capped at export limit |
| net_export_mw | MW | Site net export after battery charge/discharge; negative means import |
| curtailed_mw | MW | Wind not exported or stored because of export limit |
| contract_mw | MW | Forecast contracted volume capped at export limit |
| imbalance_mwh | MWh | Actual wind export minus contract, times 0.5 h |
| merchant/cfd/imbalance/degradation/net revenue | £ | Half-hourly revenue components |
| carbon_intensity_gco2_kwh | gCO2/kWh | Synthetic grid-intensity proxy |
