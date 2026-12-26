import plotly.express as px
import plotly.graph_objects as go

def forecast_chart(df):
    fig=go.Figure(); fig.add_scatter(x=df.timestamp,y=df.actual_wind_mw,name="Actual wind MW",line=dict(color="#0f766e"))
    fig.add_scatter(x=df.timestamp,y=df.forecast_wind_mw,name="Forecast wind MW",line=dict(color="#f59e0b",dash="dash"))
    fig.update_layout(title="Wind forecast vs actual",xaxis_title="Time",yaxis_title="MW",template="plotly_white"); return fig

def price_chart(df):
    fig=go.Figure(); fig.add_scatter(x=df.timestamp,y=df.market_index_price_gbp_mwh,name="Market Index £/MWh",line=dict(color="#2563eb"))
    fig.add_scatter(x=df.timestamp,y=df.system_price_gbp_mwh,name="System price £/MWh",line=dict(color="#dc2626",width=1))
    fig.add_hline(y=0,line_dash="dot"); fig.update_layout(title="Wholesale and imbalance prices",yaxis_title="£/MWh",template="plotly_white"); return fig

def dispatch_chart(df):
    fig=go.Figure(); fig.add_bar(x=df.timestamp,y=df.charge_mw,name="Charge MW",marker_color="#38bdf8")
    fig.add_bar(x=df.timestamp,y=-df.discharge_mw,name="Discharge MW",marker_color="#f97316")
    fig.add_scatter(x=df.timestamp,y=df.soc_pct,name="SOC %",yaxis="y2",line=dict(color="#111827"))
    fig.update_layout(title="Battery dispatch and state of charge",barmode="relative",template="plotly_white",
                      yaxis=dict(title="MW"),yaxis2=dict(title="SOC %",overlaying="y",side="right",range=[0,100])); return fig

def revenue_waterfall(kpis):
    g=kpis[kpis.strategy=="combined_value_stack"].iloc[0]
    fig=go.Figure(go.Waterfall(x=["Merchant","CfD","Imbalance","Degradation","Net"],
        y=[g.merchant_revenue_gbp,g.cfd_revenue_gbp,g.imbalance_revenue_gbp,-g.degradation_cost_gbp,g.net_revenue_gbp],
        measure=["relative","relative","relative","relative","total"]))
    fig.update_layout(title="Combined strategy revenue waterfall (£)",template="plotly_white"); return fig

def strategy_chart(kpis):
    fig=px.bar(kpis,x="incremental_vs_merchant_gbp",y="strategy_name",orientation="h",color="incremental_vs_merchant_gbp",
               title="Incremental net revenue vs merchant wind (£ / period)",template="plotly_white")
    fig.update_layout(yaxis_title="",xaxis_title="£"); return fig

def capture_chart(kpis):
    fig=px.bar(kpis,x="strategy_name",y="capture_price_gbp_mwh",title="Wind capture price (£/MWh)",template="plotly_white")
    fig.update_layout(xaxis_title="",yaxis_title="£/MWh"); return fig
