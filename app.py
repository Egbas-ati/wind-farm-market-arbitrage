import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/"src"))
import streamlit as st
from dataclasses import replace
from wind_market.analytics import strategy_kpis,daily_kpis,sensitivity_analysis,monte_carlo
from wind_market.config import SiteConfig,STRATEGIES
from wind_market.database import build_database,named_queries,run_query,qa_checks
from wind_market.reporting import write_excel,write_pdf
from wind_market.simulation import simulate_all
from wind_market.visualisation import *

st.set_page_config(page_title="UK Wind Farm & Market Arbitrage Simulator",layout="wide")
root=Path(__file__).parent
st.title("UK Wind Farm & Electricity Market Arbitrage Simulator")
st.caption("100 MW offshore wind + optional co-located battery • capture price • CfD • imbalance • curtailment • SQL/Power BI")
hero=root/"assets"/"wind_farm_market_hero.jpg"
st.image(str(hero if hero.exists() else root/"assets"/"wind_farm_market_hero.svg"),use_container_width=True)
st.info("Bundled 30-day wind/price series are synthetic and deterministic. Real Elexon/NESO API samples are stored separately with provenance. Not live trading or financial advice.")
with st.sidebar:
    st.header("Scenario inputs")
    wind=st.slider("Wind capacity MW",50,200,100,10); batt_p=st.slider("Battery power MW",0,50,20,5)
    batt_e=st.slider("Battery energy MWh",0,160,40,10); export=st.slider("Export limit MW",50,150,80,5)
    strike=st.number_input("CfD strike £/MWh (current-price input)",0,200,82)
    vol=st.slider("Price volatility multiplier",0.4,2.0,1.0,0.1); ferr=st.slider("Forecast error %",2,30,12,1)
    rte=st.slider("Battery round-trip efficiency",0.7,0.96,0.88,0.01)
    grid_charge=st.checkbox("Allow grid charging",True)
cfg=replace(SiteConfig(),wind_capacity_mw=float(wind),battery_power_mw=float(batt_p),battery_energy_mwh=float(batt_e),
            export_limit_mw=float(export),cfd_strike_gbp_mwh=float(strike),price_volatility=float(vol),
            forecast_error_pct=float(ferr),battery_round_trip_efficiency=float(rte),allow_grid_charging=grid_charge)
series,results=simulate_all(cfg); kpis=strategy_kpis(results,cfg)
strategy=st.selectbox("Strategy",list(STRATEGIES),format_func=lambda x:STRATEGIES[x],index=5)
g=results[results.strategy==strategy]; k=kpis[kpis.strategy==strategy].iloc[0]
cols=st.columns(6)
for col,label,value in zip(cols,["Generation","Capacity factor","Capture price","Net revenue","Incremental vs merchant","Curtailed"],
    [f"{k.generation_mwh:,.0f} MWh",f"{k.capacity_factor_pct:.1f}%",f"£{k.capture_price_gbp_mwh:,.2f}/MWh",f"£{k.net_revenue_gbp:,.0f}",f"£{k.incremental_vs_merchant_gbp:,.0f}",f"{k.curtailed_mwh:,.1f} MWh"]):
    col.metric(label,value)
st.plotly_chart(strategy_chart(kpis),use_container_width=True)
left,right=st.columns(2); left.plotly_chart(forecast_chart(g),use_container_width=True); right.plotly_chart(price_chart(g),use_container_width=True)
left,right=st.columns(2); left.plotly_chart(dispatch_chart(g),use_container_width=True); right.plotly_chart(revenue_waterfall(kpis),use_container_width=True)
st.plotly_chart(capture_chart(kpis),use_container_width=True)
st.subheader("Strategy KPIs"); st.dataframe(kpis,use_container_width=True)
st.subheader("Sensitivity")
if st.button("Run sensitivity analysis"): st.dataframe(sensitivity_analysis(cfg),use_container_width=True)
st.subheader("Monte Carlo scenario bands")
if st.button("Run 20 Monte Carlo scenarios"):
    _,summary=monte_carlo(cfg,runs=20); st.dataframe(summary,use_container_width=True)
st.subheader("SQL explorer")
db=build_database(root/"sample_data"/"wind_market.db",results,cfg); st.write("QA checks",qa_checks(db))
queries=named_queries(); qname=st.selectbox("Analyst query",list(queries)); st.code(queries[qname],language="sql")
st.dataframe(run_query(db,queries[qname]),use_container_width=True)
st.subheader("Downloads")
st.download_button("Download strategy KPIs CSV",kpis.to_csv(index=False),"strategy_kpis.csv","text/csv")
st.download_button("Download half-hourly results CSV",results.to_csv(index=False),"half_hourly_results.csv","text/csv")
if st.button("Generate PDF and Excel reports"):
    pdf=write_pdf(root/"sample_data"/"wind_farm_market_arbitrage_report.pdf",results,cfg)
    xlsx=write_excel(root/"sample_data"/"wind_farm_market_arbitrage_report.xlsx",results,cfg)
    st.success(f"Generated {pdf.name} and {xlsx.name} in sample_data/")
