-- 01 Capture price and capture rate by strategy
SELECT strategy,capture_price_gbp_mwh,baseload_price_gbp_mwh,100*capture_price_gbp_mwh/baseload_price_gbp_mwh capture_rate_pct FROM vw_strategy_kpis ORDER BY capture_price_gbp_mwh DESC;
-- 02 Revenue stack by strategy
SELECT strategy,merchant_revenue_gbp,cfd_revenue_gbp,imbalance_revenue_gbp,net_revenue_gbp FROM vw_strategy_kpis ORDER BY net_revenue_gbp DESC;
-- 03 Incremental value versus merchant wind
SELECT strategy,net_revenue_gbp-(SELECT net_revenue_gbp FROM vw_strategy_kpis WHERE strategy='merchant_wind') incremental_gbp FROM vw_strategy_kpis ORDER BY incremental_gbp DESC;
-- 04 Negative-price exposure
SELECT strategy,COUNT(*) periods,SUM(wind_export_mw)*0.5 negative_price_mwh,AVG(market_index_price_gbp_mwh) avg_negative_price FROM vw_negative_prices GROUP BY strategy;
-- 05 Curtailment by strategy and day
SELECT strategy,date,curtailed_mwh FROM fact_daily_kpi ORDER BY curtailed_mwh DESC LIMIT 20;
-- 06 Forecast error metrics
SELECT strategy,AVG(ABS(actual_wind_mw-forecast_wind_mw)) mae_mw,SQRT(AVG((actual_wind_mw-forecast_wind_mw)*(actual_wind_mw-forecast_wind_mw))) rmse_mw,AVG(actual_wind_mw-forecast_wind_mw) bias_mw FROM fact_half_hourly GROUP BY strategy;
-- 07 Arbitrage charge/discharge weighted prices
SELECT strategy,SUM(charge_mw*market_index_price_gbp_mwh)/NULLIF(SUM(charge_mw),0) charge_price,SUM(discharge_mw*market_index_price_gbp_mwh)/NULLIF(SUM(discharge_mw),0) discharge_price FROM fact_half_hourly GROUP BY strategy;
-- 08 Rolling 48-period price spread (merchant series)
SELECT timestamp,market_index_price_gbp_mwh,MAX(market_index_price_gbp_mwh) OVER w-MIN(market_index_price_gbp_mwh) OVER w rolling_24h_spread FROM fact_half_hourly WHERE strategy='merchant_wind' WINDOW w AS (ORDER BY timestamp ROWS BETWEEN 47 PRECEDING AND CURRENT ROW) ORDER BY rolling_24h_spread DESC LIMIT 20;
-- 09 Daily revenue ranking within strategy
SELECT strategy,date,net_revenue_gbp,RANK() OVER(PARTITION BY strategy ORDER BY net_revenue_gbp DESC) revenue_rank FROM fact_daily_kpi ORDER BY strategy,revenue_rank LIMIT 50;
-- 10 Imbalance exposure by forecast-error sign
SELECT strategy,CASE WHEN actual_wind_mw>=forecast_wind_mw THEN 'long' ELSE 'short' END position,COUNT(*) periods,SUM(imbalance_revenue_gbp) imbalance_revenue_gbp FROM fact_half_hourly GROUP BY strategy,position;
-- 11 Battery throughput and cycles
SELECT strategy,SUM(charge_mw)*0.5 charged_mwh,SUM(discharge_mw)*0.5 discharged_mwh,SUM(discharge_mw)*0.5/40 equivalent_full_cycles FROM fact_half_hourly GROUP BY strategy;
-- 12 Export-limit utilisation
SELECT strategy,MAX(net_export_mw) peak_export_mw,AVG(net_export_mw) avg_export_mw,SUM(CASE WHEN net_export_mw>=79.9 THEN 1 ELSE 0 END) periods_at_limit FROM fact_half_hourly GROUP BY strategy;
-- 13 Price duration buckets
SELECT CASE WHEN market_index_price_gbp_mwh<0 THEN '<0' WHEN market_index_price_gbp_mwh<50 THEN '0-50' WHEN market_index_price_gbp_mwh<100 THEN '50-100' WHEN market_index_price_gbp_mwh<150 THEN '100-150' ELSE '150+' END price_bucket,COUNT(*) periods,AVG(actual_wind_mw) avg_wind_mw FROM fact_half_hourly WHERE strategy='merchant_wind' GROUP BY price_bucket;
-- 14 Best and worst settlement periods for combined strategy
SELECT timestamp,actual_wind_mw,market_index_price_gbp_mwh,net_revenue_gbp FROM fact_half_hourly WHERE strategy='combined_value_stack' ORDER BY net_revenue_gbp DESC LIMIT 10;
-- 15 SOC constraint audit
SELECT strategy,MIN(soc_pct) min_soc_pct,MAX(soc_pct) max_soc_pct,SUM(CASE WHEN soc_pct<9.999 OR soc_pct>90.001 THEN 1 ELSE 0 END) soc_breaches FROM fact_half_hourly GROUP BY strategy;
