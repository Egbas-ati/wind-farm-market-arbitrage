import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from wind_market.analytics import daily_kpis,strategy_kpis
from wind_market.config import STRATEGIES,SiteConfig
from wind_market.simulation import simulate_all
root=Path(__file__).resolve().parents[1]; out=root/"sample_data"/"powerbi"; out.mkdir(parents=True,exist_ok=True)
cfg=SiteConfig(); _,res=simulate_all(cfg)
fact=res.copy(); fact["timestamp"]=fact["timestamp"].astype(str); fact.to_csv(out/"fact_half_hourly.csv",index=False)
daily=daily_kpis(res,cfg); daily["date"]=daily["date"].astype(str); daily.to_csv(out/"fact_daily_kpi.csv",index=False)
strategy_kpis(res,cfg).to_csv(out/"strategy_kpis.csv",index=False)
pd.DataFrame([{"strategy":k,"strategy_name":v,"is_perfect_foresight":k=="perfect_foresight"} for k,v in STRATEGIES.items()]).to_csv(out/"dim_strategy.csv",index=False)
dates=pd.to_datetime(res.timestamp).dt.normalize().drop_duplicates().sort_values()
pd.DataFrame({"date":dates.dt.date.astype(str),"year":dates.dt.year,"month":dates.dt.month,"day":dates.dt.day,"weekday":dates.dt.day_name()}).to_csv(out/"dim_date.csv",index=False)
pd.DataFrame([{"asset_id":"WIND100","asset_name":"Offshore wind farm","capacity_mw":100,"energy_mwh":""},
{"asset_id":"BESS20_40","asset_name":"Co-located battery","capacity_mw":20,"energy_mwh":40}]).to_csv(out/"dim_asset.csv",index=False)
print("Power BI CSVs written to",out)
