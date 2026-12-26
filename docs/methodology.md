# Methodology

## Scope
Half-hourly screening simulation of a 100 MW UK offshore wind farm (20 × 5 MW representative turbines) with optional 20 MW/40 MWh co-located battery and 80 MW export limit. Default period is 30 synthetic days.

## Wind model
Wind speed follows a deterministic autoregressive weather-regime process. Farm output uses a representative power curve: zero below 3 m/s, cubic interpolation to rated output at 12 m/s, rated output to 25 m/s, zero above cut-out. Wake loss (7%), electrical loss (2%) and availability (about 97%) are explicit assumptions. Forecast wind speed is actual speed perturbed by a correlated error process; forecast power uses the same curve and losses.

## Market model
Synthetic Market Index price combines a GB-like daily demand shape, inverse relationship with wind output, autoregressive volatility, spikes and negative-price events in high-wind/low-demand periods. System price adds a spread linked to forecast-error direction and noise. These series are calibrated to plausible ranges, not copied from a settlement period.

Contracted volume is forecast wind export capped at the export limit. Merchant revenue values net export at Market Index price. Imbalance adjustment values `(actual wind export − contract) × (system price − Market Index price)`, avoiding double counting. This is a simplified exposure model, not BSC settlement.

## CfD simplification
CfD revenue is `(strike − Market Index reference price) × eligible wind export`. The default £82/MWh is a current-price screening input. It is not the AR6 £58.87/MWh figure, which was in 2012 prices. A toggle suspends difference payments in negative-reference-price periods as a simplification. Real CfD reference prices, metering, negative-price rules, indexation, battery charging source and allocation/contract terms are more complex and must be checked against the contract and LCCC guidance. Battery discharge is not treated as CfD-eligible generation.

## Battery dispatch
Rule-based strategies respect 10–90% SOC, 20 MW charge/discharge limits, 88% round-trip efficiency split symmetrically, export limit and degradation cost of £12/MWh throughput. Charging from otherwise-curtailed wind has no export opportunity cost; other charging reduces net export or imports from grid if allowed. Strategies are price arbitrage, curtailment capture, forecast-error mitigation and combined scoring. Within-sample price quantiles are a transparent screening proxy for a price forecast, so realistic-strategy results still contain some information advantage.

Perfect foresight uses dynamic programming over discretised SOC/action levels with actual future wind and prices. It is an upper-bound benchmark, not achievable trading performance.

## KPIs
Capture price is wind-export-weighted Market Index price. Capture rate divides capture price by time-weighted baseload price. Capacity factor uses net actual wind before export curtailment. Carbon avoided multiplies net export by DESNZ 2026 electricity factor 0.13096 tCO2e/MWh; this is an accounting proxy, not marginal grid displacement.

## Limitations
No turbine-specific power curves, metocean data, wake modelling, outages by component, network constraint actions, Balancing Mechanism bids/offers, ancillary services, capacity market, REGOs, network charges, taxes, financing, market liquidity, bid-offer spreads, gate closure, intraday trading, forecast updates, or settlement-grade CfD/imbalance rules. Results are for portfolio screening and education, not investment or trading decisions.
