"""Documented clients/parsers for official GB open-data APIs.

Network calls are explicit and small. Bundled simulation series remain synthetic;
real samples are saved separately with provenance metadata.
"""
import json, urllib.parse, urllib.request
import pandas as pd

ELEXON_BASE="https://data.elexon.co.uk/bmrs/api/v1"
NESO_CKAN="https://api.neso.energy/api/3/action"
CARBON_BASE="https://api.carbonintensity.org.uk"

def _get_json(url,timeout=30):
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"wind-farm-market-arbitrage/0.1 (portfolio research)"})
    with urllib.request.urlopen(req,timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def parse_elexon_market_index(payload):
    rows=payload.get("data",[]) if isinstance(payload,dict) else []
    df=pd.DataFrame(rows)
    if df.empty: return df
    df=df.rename(columns={"startTime":"timestamp","price":"market_index_price_gbp_mwh","volume":"volume_mwh"})
    df["timestamp"]=pd.to_datetime(df["timestamp"],utc=True)
    return df.sort_values("timestamp").reset_index(drop=True)

def fetch_elexon_market_index(start,end,provider="APXMIDP"):
    q=urllib.parse.urlencode({"from":start,"to":end,"dataProviders":provider,"format":"json"})
    url=f"{ELEXON_BASE}/balancing/pricing/market-index?{q}"
    return url,parse_elexon_market_index(_get_json(url))

def parse_elexon_system_prices(payload):
    rows=payload.get("data",[]) if isinstance(payload,dict) else []
    df=pd.DataFrame(rows)
    if df.empty: return df
    df=df.rename(columns={"startTime":"timestamp","systemSellPrice":"system_sell_price_gbp_mwh","systemBuyPrice":"system_buy_price_gbp_mwh"})
    df["timestamp"]=pd.to_datetime(df["timestamp"],utc=True)
    return df.sort_values("timestamp").reset_index(drop=True)

def fetch_elexon_system_prices(settlement_date):
    url=f"{ELEXON_BASE}/balancing/settlement/system-prices/{settlement_date}?format=json"
    return url,parse_elexon_system_prices(_get_json(url))

def parse_neso_ckan_records(payload):
    result=payload.get("result",{}) if isinstance(payload,dict) else {}
    return pd.DataFrame(result.get("records",[]))

def fetch_neso_dataset_resources(dataset_id="day-ahead-wind-forecast"):
    q=urllib.parse.urlencode({"id":dataset_id}); url=f"{NESO_CKAN}/package_show?{q}"
    payload=_get_json(url); resources=payload.get("result",{}).get("resources",[])
    return url,pd.DataFrame(resources)

def fetch_neso_datastore(resource_id,limit=96):
    q=urllib.parse.urlencode({"resource_id":resource_id,"limit":limit}); url=f"{NESO_CKAN}/datastore_search?{q}"
    return url,parse_neso_ckan_records(_get_json(url))

def parse_carbon_intensity(payload):
    rows=payload.get("data",[]) if isinstance(payload,dict) else []
    out=[]
    for r in rows:
        inten=r.get("intensity",{})
        out.append({"from":r.get("from"),"to":r.get("to"),"forecast_gco2_kwh":inten.get("forecast"),"actual_gco2_kwh":inten.get("actual"),"index":inten.get("index")})
    df=pd.DataFrame(out)
    if not df.empty:
        df["from"]=pd.to_datetime(df["from"],utc=True); df["to"]=pd.to_datetime(df["to"],utc=True)
    return df

def fetch_carbon_intensity_current():
    url=f"{CARBON_BASE}/intensity"; return url,parse_carbon_intensity(_get_json(url))
