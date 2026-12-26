-- SQLite star schema. Portability: replace TEXT timestamps with TIMESTAMP/TIMESTAMPTZ
-- in PostgreSQL/SQL Server and adapt AUTOINCREMENT/IDENTITY as required.
PRAGMA foreign_keys=ON;
DROP VIEW IF EXISTS vw_strategy_kpis;
DROP VIEW IF EXISTS vw_daily_kpis;
DROP VIEW IF EXISTS vw_negative_prices;
DROP TABLE IF EXISTS fact_half_hourly;
DROP TABLE IF EXISTS fact_daily_kpi;
DROP TABLE IF EXISTS dim_strategy;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_asset;
CREATE TABLE dim_strategy(strategy TEXT PRIMARY KEY,strategy_name TEXT NOT NULL,is_perfect_foresight INTEGER NOT NULL DEFAULT 0);
CREATE TABLE dim_date(date TEXT PRIMARY KEY,year INTEGER,month INTEGER,day INTEGER,weekday TEXT);
CREATE TABLE dim_asset(asset_id TEXT PRIMARY KEY,asset_name TEXT,capacity_mw REAL,energy_mwh REAL);
CREATE TABLE fact_half_hourly(
 strategy TEXT NOT NULL REFERENCES dim_strategy(strategy),timestamp TEXT NOT NULL,settlement_date TEXT,settlement_period INTEGER,
 wind_speed_ms REAL,actual_wind_mw REAL,forecast_wind_mw REAL,availability_pct REAL,
 market_index_price_gbp_mwh REAL,system_price_gbp_mwh REAL,charge_mw REAL,discharge_mw REAL,soc_mwh REAL,soc_pct REAL,
 wind_export_mw REAL,net_export_mw REAL,curtailed_mw REAL,imbalance_mwh REAL,
 merchant_revenue_gbp REAL,cfd_revenue_gbp REAL,imbalance_revenue_gbp REAL,degradation_cost_gbp REAL,net_revenue_gbp REAL,
 PRIMARY KEY(strategy,timestamp));
CREATE TABLE fact_daily_kpi(
 strategy TEXT NOT NULL REFERENCES dim_strategy(strategy),date TEXT NOT NULL,generation_mwh REAL,export_mwh REAL,
 curtailed_mwh REAL,charged_mwh REAL,discharged_mwh REAL,net_revenue_gbp REAL,merchant_revenue_gbp REAL,
 cfd_revenue_gbp REAL,imbalance_revenue_gbp REAL,mean_price_gbp_mwh REAL,forecast_mae_mw REAL,
 PRIMARY KEY(strategy,date));
CREATE INDEX idx_fact_strategy_time ON fact_half_hourly(strategy,timestamp);
CREATE INDEX idx_fact_price ON fact_half_hourly(market_index_price_gbp_mwh);
CREATE INDEX idx_daily_strategy_date ON fact_daily_kpi(strategy,date);
CREATE VIEW vw_strategy_kpis AS
SELECT strategy,SUM(actual_wind_mw)*0.5 generation_mwh,SUM(net_export_mw)*0.5 net_export_mwh,
SUM(curtailed_mw)*0.5 curtailed_mwh,SUM(charge_mw)*0.5 charged_mwh,SUM(discharge_mw)*0.5 discharged_mwh,
SUM(wind_export_mw*market_index_price_gbp_mwh)/NULLIF(SUM(wind_export_mw),0) capture_price_gbp_mwh,
AVG(market_index_price_gbp_mwh) baseload_price_gbp_mwh,SUM(net_revenue_gbp) net_revenue_gbp,
SUM(merchant_revenue_gbp) merchant_revenue_gbp,SUM(cfd_revenue_gbp) cfd_revenue_gbp,
SUM(imbalance_revenue_gbp) imbalance_revenue_gbp,MAX(net_export_mw) peak_export_mw
FROM fact_half_hourly GROUP BY strategy;
CREATE VIEW vw_daily_kpis AS SELECT * FROM fact_daily_kpi;
CREATE VIEW vw_negative_prices AS
SELECT * FROM fact_half_hourly WHERE market_index_price_gbp_mwh<0;
