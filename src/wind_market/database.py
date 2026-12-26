import sqlite3
from pathlib import Path
import pandas as pd
from .analytics import daily_kpis
from .config import SiteConfig, STRATEGIES

ROOT=Path(__file__).resolve().parents[2]
FACT_COLS=["strategy","timestamp","settlement_date","settlement_period","wind_speed_ms","actual_wind_mw","forecast_wind_mw","availability_pct","market_index_price_gbp_mwh","system_price_gbp_mwh","charge_mw","discharge_mw","soc_mwh","soc_pct","wind_export_mw","net_export_mw","curtailed_mw","imbalance_mwh","merchant_revenue_gbp","cfd_revenue_gbp","imbalance_revenue_gbp","degradation_cost_gbp","net_revenue_gbp"]

def _clean(df):
    out=df.copy()
    for c in out.columns:
        if str(out[c].dtype).startswith("datetime64"): out[c]=out[c].astype(str)
    return out

def build_database(db_path,results,cfg=SiteConfig()):
    db_path=Path(db_path); db_path.parent.mkdir(parents=True,exist_ok=True)
    if db_path.exists(): db_path.unlink()
    con=sqlite3.connect(db_path)
    con.executescript((ROOT/"sql"/"schema.sql").read_text())
    pd.DataFrame([{"strategy":k,"strategy_name":v,"is_perfect_foresight":int(k=="perfect_foresight")} for k,v in STRATEGIES.items()]).to_sql("dim_strategy",con,if_exists="append",index=False)
    dates=pd.to_datetime(results.timestamp).dt.normalize().drop_duplicates().sort_values()
    pd.DataFrame({"date":dates.dt.date.astype(str),"year":dates.dt.year,"month":dates.dt.month,"day":dates.dt.day,"weekday":dates.dt.day_name()}).to_sql("dim_date",con,if_exists="append",index=False)
    pd.DataFrame([{"asset_id":"WIND100","asset_name":"Offshore wind farm","capacity_mw":cfg.wind_capacity_mw,"energy_mwh":None},
                  {"asset_id":"BESS20_40","asset_name":"Co-located battery","capacity_mw":cfg.battery_power_mw,"energy_mwh":cfg.battery_energy_mwh}]).to_sql("dim_asset",con,if_exists="append",index=False)
    _clean(results[FACT_COLS]).to_sql("fact_half_hourly",con,if_exists="append",index=False)
    daily=daily_kpis(results,cfg); daily["date"]=daily["date"].astype(str)
    daily[["strategy","date","generation_mwh","export_mwh","curtailed_mwh","charged_mwh","discharged_mwh","net_revenue_gbp","merchant_revenue_gbp","cfd_revenue_gbp","imbalance_revenue_gbp","mean_price_gbp_mwh","forecast_mae_mw"]].to_sql("fact_daily_kpi",con,if_exists="append",index=False)
    con.commit(); con.close(); return db_path

def named_queries():
    text=(ROOT/"sql"/"queries.sql").read_text(); queries={}; name=None; buf=[]
    for line in text.splitlines():
        if line.startswith("-- "):
            if name: queries[name]="\n".join(buf).strip()
            name=line[3:].strip(); buf=[]
        elif name: buf.append(line)
    if name: queries[name]="\n".join(buf).strip()
    return queries

def run_query(db_path,query):
    con=sqlite3.connect(db_path)
    try: return pd.read_sql_query(query,con)
    finally: con.close()

def qa_checks(db_path):
    con=sqlite3.connect(db_path)
    checks={}
    for name,sql in {
        "fact_rows":"SELECT COUNT(*) FROM fact_half_hourly",
        "daily_rows":"SELECT COUNT(*) FROM fact_daily_kpi",
        "soc_breaches":"SELECT COUNT(*) FROM fact_half_hourly WHERE soc_pct<9.999 OR soc_pct>90.001",
        "export_breaches":"SELECT COUNT(*) FROM fact_half_hourly WHERE net_export_mw>80.001",
        "strategies":"SELECT COUNT(DISTINCT strategy) FROM fact_half_hourly",
    }.items(): checks[name]=int(con.execute(sql).fetchone()[0])
    con.close(); return checks
