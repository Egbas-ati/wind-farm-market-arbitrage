import numpy as np, pandas as pd
from dataclasses import replace
from .config import SiteConfig, STRATEGIES

def forecast_metrics(df):
    err=df.actual_wind_mw-df.forecast_wind_mw
    return {"mae_mw":float(err.abs().mean()),"rmse_mw":float(np.sqrt((err**2).mean())),"bias_mw":float(err.mean())}

def strategy_kpis(results,cfg=SiteConfig()):
    dt=cfg.dt_hours; base=None; rows=[]
    merchant=results[results.strategy=="merchant_wind"]
    base_curtailed=merchant.curtailed_mw.sum()*dt if len(merchant) else np.nan
    baseload=results.drop_duplicates("timestamp").market_index_price_gbp_mwh.mean()
    for strategy,g in results.groupby("strategy",sort=False):
        wind_mwh=g.actual_wind_mw.sum()*dt; export_mwh=g.wind_export_mw.sum()*dt
        net_export_mwh=g.net_export_mw.sum()*dt; curtailed=g.curtailed_mw.sum()*dt
        charged=g.charge_mw.sum()*dt; discharged=g.discharge_mw.sum()*dt
        capture=(g.wind_export_mw*g.market_index_price_gbp_mwh).sum()/g.wind_export_mw.sum() if g.wind_export_mw.sum() else np.nan
        neg=g[g.market_index_price_gbp_mwh<0]
        fm=forecast_metrics(g)
        # Spread captured: discharge weighted price minus charge weighted price (screening metric).
        d_price=(g.discharge_mw*g.market_index_price_gbp_mwh).sum()/g.discharge_mw.sum() if g.discharge_mw.sum() else np.nan
        c_price=(g.charge_mw*g.market_index_price_gbp_mwh).sum()/g.charge_mw.sum() if g.charge_mw.sum() else np.nan
        rows.append({
            "strategy":strategy,"strategy_name":STRATEGIES[strategy],
            "generation_mwh":wind_mwh,"wind_export_mwh":export_mwh,"net_export_mwh":net_export_mwh,
            "capacity_factor_pct":100*g.actual_wind_mw.mean()/cfg.wind_capacity_mw,
            "availability_pct":g.availability_pct.mean(),"curtailed_mwh":curtailed,
            "curtailment_avoided_mwh":base_curtailed-curtailed,
            "capture_price_gbp_mwh":capture,"baseload_price_gbp_mwh":baseload,
            "capture_rate_pct":100*capture/baseload if baseload else np.nan,
            "merchant_revenue_gbp":g.merchant_revenue_gbp.sum(),"cfd_revenue_gbp":g.cfd_revenue_gbp.sum(),
            "imbalance_revenue_gbp":g.imbalance_revenue_gbp.sum(),"degradation_cost_gbp":g.degradation_cost_gbp.sum(),
            "net_revenue_gbp":g.net_revenue_gbp.sum(),
            "charged_mwh":charged,"discharged_mwh":discharged,
            "equivalent_full_cycles":discharged/cfg.battery_energy_mwh if cfg.battery_energy_mwh else 0,
            "round_trip_efficiency_pct":100*cfg.battery_round_trip_efficiency,
            "arbitrage_spread_captured_gbp_mwh":d_price-c_price if discharged and charged else np.nan,
            "forecast_mae_mw":fm["mae_mw"],"forecast_rmse_mw":fm["rmse_mw"],"forecast_bias_mw":fm["bias_mw"],
            "negative_price_mwh":neg.wind_export_mw.sum()*dt,"negative_price_periods":len(neg),
            "peak_export_mw":g.net_export_mw.max(),
            "carbon_avoided_tco2e":max(net_export_mwh,0)*cfg.carbon_factor_tco2e_mwh,
            "end_soc_pct":g.soc_pct.iloc[-1] if len(g) else np.nan,
        })
    out=pd.DataFrame(rows)
    base_rev=out.loc[out.strategy=="merchant_wind","net_revenue_gbp"].iloc[0]
    out["incremental_vs_merchant_gbp"]=out.net_revenue_gbp-base_rev
    order={k:i for i,k in enumerate(STRATEGIES)}; out["sort"]=out.strategy.map(order)
    return out.sort_values("sort").drop(columns="sort").reset_index(drop=True)

def daily_kpis(results,cfg=SiteConfig()):
    dt=cfg.dt_hours; df=results.copy(); df["date"]=pd.to_datetime(df.timestamp).dt.date
    g=df.groupby(["strategy","strategy_name","date"],as_index=False).agg(
        generation_mwh=("actual_wind_mw",lambda x:x.sum()*dt),export_mwh=("net_export_mw",lambda x:x.sum()*dt),
        curtailed_mwh=("curtailed_mw",lambda x:x.sum()*dt),charged_mwh=("charge_mw",lambda x:x.sum()*dt),
        discharged_mwh=("discharge_mw",lambda x:x.sum()*dt),net_revenue_gbp=("net_revenue_gbp","sum"),
        merchant_revenue_gbp=("merchant_revenue_gbp","sum"),cfd_revenue_gbp=("cfd_revenue_gbp","sum"),
        imbalance_revenue_gbp=("imbalance_revenue_gbp","sum"),mean_price_gbp_mwh=("market_index_price_gbp_mwh","mean"),
        forecast_mae_mw=("actual_wind_mw",lambda x:np.nan))
    # forecast MAE needs paired columns; compute separately and merge.
    df["abs_error"]=(df.actual_wind_mw-df.forecast_wind_mw).abs()
    mae=df.groupby(["strategy","date"],as_index=False).abs_error.mean().rename(columns={"abs_error":"forecast_mae_mw_calc"})
    g=g.drop(columns="forecast_mae_mw").merge(mae,on=["strategy","date"]).rename(columns={"forecast_mae_mw_calc":"forecast_mae_mw"})
    return g

def sensitivity_analysis(cfg=SiteConfig()):
    from .simulation import simulate_all
    cases=[
        ("Base",{}),("Wind speed +10% (proxy CF)",{"seed":cfg.seed}), # handled via price? replaced below
    ]
    # Explicit parameter cases; wind CF sensitivity is represented by availability/wake changes.
    specs=[
        ("Base",{}),
        ("Higher wind availability", {"base_availability_pct":99.0,"wake_loss_pct":4.0}),
        ("Lower wind availability", {"base_availability_pct":93.0,"wake_loss_pct":10.0}),
        ("Price volatility +50%", {"price_volatility":cfg.price_volatility*1.5}),
        ("Price volatility -50%", {"price_volatility":cfg.price_volatility*0.5}),
        ("Battery 10MW/20MWh", {"battery_power_mw":10.0,"battery_energy_mwh":20.0}),
        ("Battery 20MW/80MWh", {"battery_power_mw":20.0,"battery_energy_mwh":80.0}),
        ("RTE 80%", {"battery_round_trip_efficiency":0.80}),
        ("RTE 92%", {"battery_round_trip_efficiency":0.92}),
        ("CfD strike £65/MWh", {"cfd_strike_gbp_mwh":65.0}),
        ("CfD strike £100/MWh", {"cfd_strike_gbp_mwh":100.0}),
        ("Export limit 80MW", {"export_limit_mw":80.0}),
        ("Export limit 100MW", {"export_limit_mw":100.0}),
        ("Forecast error 20%", {"forecast_error_pct":20.0}),
        ("Forecast error 6%", {"forecast_error_pct":6.0}),
    ]
    rows=[]
    for name,changes in specs:
        c=replace(cfg,**changes); _,res=simulate_all(c); k=strategy_kpis(res,c)
        combined=k[k.strategy=="combined_value_stack"].iloc[0]; cfd=k[k.strategy=="cfd_wind"].iloc[0]; merch=k[k.strategy=="merchant_wind"].iloc[0]
        rows.append({"case":name,"merchant_net_revenue_gbp":merch.net_revenue_gbp,"cfd_net_revenue_gbp":cfd.net_revenue_gbp,
                     "combined_net_revenue_gbp":combined.net_revenue_gbp,"combined_incremental_gbp":combined.incremental_vs_merchant_gbp,
                     "capture_price_gbp_mwh":combined.capture_price_gbp_mwh,"curtailed_mwh":combined.curtailed_mwh})
    return pd.DataFrame(rows)

def monte_carlo(cfg=SiteConfig(),runs=30):
    from .simulation import simulate_all
    rows=[]
    for i in range(runs):
        c=replace(cfg,seed=cfg.seed+1000+i,price_volatility=float(np.clip(np.random.default_rng(cfg.seed+i).normal(1,0.18),0.55,1.6)),
                  forecast_error_pct=float(np.clip(np.random.default_rng(cfg.seed+500+i).normal(cfg.forecast_error_pct,3),4,24)))
        _,res=simulate_all(c); k=strategy_kpis(res,c)
        for _,r in k.iterrows(): rows.append({"run":i,"strategy":r.strategy,"net_revenue_gbp":r.net_revenue_gbp,"incremental_vs_merchant_gbp":r.incremental_vs_merchant_gbp,"capture_price_gbp_mwh":r.capture_price_gbp_mwh})
    raw=pd.DataFrame(rows)
    summary=raw.groupby("strategy").agg(
        net_revenue_p10=("net_revenue_gbp",lambda x:x.quantile(.1)),net_revenue_p50=("net_revenue_gbp",lambda x:x.quantile(.5)),net_revenue_p90=("net_revenue_gbp",lambda x:x.quantile(.9)),
        incremental_p10=("incremental_vs_merchant_gbp",lambda x:x.quantile(.1)),incremental_p50=("incremental_vs_merchant_gbp",lambda x:x.quantile(.5)),incremental_p90=("incremental_vs_merchant_gbp",lambda x:x.quantile(.9))).reset_index()
    return raw,summary
