"""Fetch a small provenance-stamped real sample from official APIs.

Run explicitly; the simulator does not depend on network access.
"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from wind_market.data_sources import *

out=Path(__file__).resolve().parents[1]/"sample_data"/"real_api"; out.mkdir(parents=True,exist_ok=True)
meta={"retrieved_at_utc":datetime.now(timezone.utc).isoformat(),"samples":[]}
jobs=[]
try:
    url,df=fetch_elexon_market_index("2026-12-20T00:00Z","2026-12-21T00:00Z")
    df.to_csv(out/"elexon_market_index_2026-12-20.csv",index=False); jobs.append(("Elexon Market Index Data",url,len(df),"2026-12-20 settlement day (provider APXMIDP)"))
except Exception as e: jobs.append(("Elexon Market Index Data",str(e),0,"failed"))
try:
    url,df=fetch_elexon_system_prices("2026-12-20")
    df.to_csv(out/"elexon_system_prices_2026-12-20.csv",index=False); jobs.append(("Elexon system prices",url,len(df),"2026-12-20 settlement day"))
except Exception as e: jobs.append(("Elexon system prices",str(e),0,"failed"))
try:
    url,resources=fetch_neso_dataset_resources("day-ahead-wind-forecast")
    resources.to_csv(out/"neso_day_ahead_wind_forecast_resources.csv",index=False)
    jobs.append(("NESO day-ahead wind forecast resources",url,len(resources),"resource catalogue at retrieval"))
    # Fetch first datastore-active resource if present.
    cand=resources[resources.get("datastore_active",False)==True] if "datastore_active" in resources else resources.head(1)
    if len(cand):
        rid=str(cand.iloc[0]["id"]); url2,df=fetch_neso_datastore(rid,limit=96)
        df.to_csv(out/"neso_day_ahead_wind_forecast_sample.csv",index=False)
        jobs.append(("NESO day-ahead wind forecast sample",url2,len(df),"first 96 records returned"))
except Exception as e: jobs.append(("NESO wind forecast",str(e),0,"failed"))
try:
    url,df=fetch_carbon_intensity_current(); df.to_csv(out/"neso_carbon_intensity_current.csv",index=False)
    jobs.append(("NESO Carbon Intensity current",url,len(df),"current half hour at retrieval"))
except Exception as e: jobs.append(("NESO Carbon Intensity",str(e),0,"failed"))
meta["samples"]=[{"dataset":a,"endpoint_or_error":b,"rows":c,"period":d} for a,b,c,d in jobs]
(out/"provenance.json").write_text(json.dumps(meta,indent=2))
print(json.dumps(meta,indent=2))
