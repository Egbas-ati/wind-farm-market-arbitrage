from pathlib import Path
import pandas as pd
from .analytics import strategy_kpis,daily_kpis,sensitivity_analysis
from .config import SiteConfig

def _safe(df):
    out=df.copy()
    for c in out.columns:
        if str(out[c].dtype).startswith("datetime64"): out[c]=out[c].dt.tz_localize(None) if getattr(out[c].dt,"tz",None) else out[c]
    return out

def write_excel(path,results,cfg=SiteConfig(),include_sensitivity=True):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    kpis=strategy_kpis(results,cfg); daily=daily_kpis(results,cfg)
    with pd.ExcelWriter(path,engine="openpyxl") as w:
        _safe(kpis).to_excel(w,sheet_name="Strategy KPIs",index=False)
        _safe(daily).to_excel(w,sheet_name="Daily KPIs",index=False)
        if include_sensitivity: sensitivity_analysis(cfg).to_excel(w,sheet_name="Sensitivity",index=False)
        _safe(results[results.strategy=="combined_value_stack"].head(500)).to_excel(w,sheet_name="Combined Sample",index=False)
        pd.DataFrame([{"parameter":k,"value":v} for k,v in cfg.__dict__.items()]).to_excel(w,sheet_name="Inputs",index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions
            for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=min(36,max(13,len(str(col[0].value))+2))
    return path

def write_pdf(path,results,cfg=SiteConfig()):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    kpis=strategy_kpis(results,cfg); comb=kpis[kpis.strategy=="combined_value_stack"].iloc[0]; merch=kpis[kpis.strategy=="merchant_wind"].iloc[0]
    with PdfPages(path) as pdf:
        fig,ax=plt.subplots(figsize=(11.7,8.3)); ax.axis("off")
        text=(f"UK Wind Farm & Electricity Market Arbitrage Simulator\n30-Day Sample Engineering Report\n\n"
              f"Author: Atigbi Egbaseimokumor\nSite: {cfg.wind_capacity_mw:g} MW offshore wind + {cfg.battery_power_mw:g} MW / {cfg.battery_energy_mwh:g} MWh battery\n"
              f"Export limit: {cfg.export_limit_mw:g} MW | Resolution: {cfg.interval_minutes} minutes\n\n"
              f"Generation: {comb.generation_mwh:,.0f} MWh | Capacity factor: {comb.capacity_factor_pct:.1f}%\n"
              f"Capture price: £{comb.capture_price_gbp_mwh:,.2f}/MWh | Capture rate: {comb.capture_rate_pct:.1f}%\n"
              f"Merchant net revenue: £{merch.net_revenue_gbp:,.0f}\nCombined value-stack net revenue: £{comb.net_revenue_gbp:,.0f}\n"
              f"Incremental value: £{comb.incremental_vs_merchant_gbp:,.0f}\nCurtailed energy: {comb.curtailed_mwh:,.1f} MWh\n\n"
              "Important: bundled wind/price series are synthetic and deterministic.\n"
              "Real Elexon/NESO API samples are stored separately with provenance.\n"
              "Not live trading, investment advice or a settlement-grade CfD model.")
        ax.text(.06,.94,text,va="top",fontsize=15); pdf.savefig(fig); plt.close(fig)
        fig,ax=plt.subplots(figsize=(11.7,8.3)); ax.barh(kpis.strategy_name,kpis.incremental_vs_merchant_gbp,color="#0f766e")
        ax.set_xlabel("Incremental net revenue vs merchant wind (£)"); ax.set_title("Strategy comparison"); ax.grid(axis="x",alpha=.25); fig.tight_layout(); pdf.savefig(fig); plt.close(fig)
        fig,ax=plt.subplots(figsize=(11.7,8.3)); ax.axis("off")
        cols=["strategy_name","generation_mwh","capture_price_gbp_mwh","curtailed_mwh","net_revenue_gbp","incremental_vs_merchant_gbp"]
        table=ax.table(cellText=kpis[cols].round(1).values,colLabels=["Strategy","Generation MWh","Capture £/MWh","Curtailed MWh","Net revenue £","Incremental £"],loc="center",cellLoc="center")
        table.auto_set_font_size(False); table.set_fontsize(8.5); table.scale(1,1.7); ax.set_title("Strategy KPI summary",fontsize=16,pad=20); pdf.savefig(fig); plt.close(fig)
    return path
