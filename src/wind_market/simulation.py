import numpy as np
import pandas as pd
from .config import SiteConfig, STRATEGIES

def turbine_power_mw(wind_speed_ms, cfg=SiteConfig()):
    """Representative farm power curve: cubic between cut-in and rated, flat to cut-out."""
    v=np.asarray(wind_speed_ms,dtype=float)
    frac=np.zeros_like(v)
    mid=(v>=cfg.cut_in_ms)&(v<cfg.rated_ms)
    frac[mid]=(v[mid]**3-cfg.cut_in_ms**3)/(cfg.rated_ms**3-cfg.cut_in_ms**3)
    frac[(v>=cfg.rated_ms)&(v<cfg.cut_out_ms)]=1.0
    return np.clip(frac,0,1)*cfg.wind_capacity_mw

def generate_market_series(cfg=SiteConfig()):
    """Deterministic synthetic half-hourly wind/price series calibrated to plausible GB ranges.

    This is NOT measured site or market data. Real API samples are stored separately
    for provenance/calibration; see docs/data_sources.md.
    """
    rng=np.random.default_rng(cfg.seed)
    n=int(cfg.days*24*60/cfg.interval_minutes)
    ts=pd.date_range(cfg.start,periods=n,freq=f"{cfg.interval_minutes}min",tz="Europe/London")
    t=np.arange(n); hour=ts.hour+ts.minute/60
    # Weather regimes: slow AR(1) latent state plus diurnal component.
    latent=np.zeros(n); eps=rng.normal(0,1,n)
    for i in range(1,n): latent[i]=0.985*latent[i-1]+np.sqrt(1-0.985**2)*eps[i]
    wind_speed=np.clip(10.4+2.8*latent+0.45*np.sin(2*np.pi*(hour-4)/24)+rng.normal(0,0.55,n),0,31)
    # Forecast made with correlated error; error scale is an explicit assumption.
    fc_latent=np.zeros(n); fe=rng.normal(0,1,n)
    for i in range(1,n): fc_latent[i]=0.92*fc_latent[i-1]+np.sqrt(1-0.92**2)*fe[i]
    forecast_speed=np.clip(wind_speed*(1+cfg.forecast_error_pct/100*0.55*fc_latent)+rng.normal(0,0.35,n),0,31)
    availability=np.clip(cfg.base_availability_pct+rng.normal(0,1.1,n)-np.where(rng.random(n)<0.006,18,0),72,100)
    loss=(1-cfg.wake_loss_pct/100)*(1-cfg.electrical_loss_pct/100)
    gross=turbine_power_mw(wind_speed,cfg)
    actual=np.clip(gross*loss*availability/100,0,cfg.wind_capacity_mw)
    forecast=np.clip(turbine_power_mw(forecast_speed,cfg)*loss*cfg.base_availability_pct/100,0,cfg.wind_capacity_mw)
    # GB-like price: demand shape, inverse wind effect, volatility, spikes, negative-price events.
    demand_shape=0.82+0.20*np.exp(-((hour-8.5)**2)/7)+0.34*np.exp(-((hour-17.5)**2)/5)-0.18*np.exp(-((hour-3.5)**2)/6)
    wind_cf=actual/cfg.wind_capacity_mw
    price_latent=np.zeros(n); pe=rng.normal(0,1,n)
    for i in range(1,n): price_latent[i]=0.88*price_latent[i-1]+np.sqrt(1-0.88**2)*pe[i]
    price=cfg.price_level_gbp_mwh*demand_shape-58*(wind_cf-0.42)+cfg.price_volatility*(17*price_latent+rng.normal(0,8,n))
    spikes=rng.random(n)<0.012
    price=np.where(spikes,price+rng.uniform(90,260,n),price)
    # Negative prices concentrated in high-wind, low-demand periods.
    neg=(wind_cf>0.78)&(demand_shape<0.92)&(rng.random(n)<0.55)
    price=np.where(neg,-rng.uniform(2,55,n),price)
    price=np.clip(price,-80,650)
    # System/imbalance price: market index plus spread linked to forecast error direction.
    error_mw=actual-forecast
    system=np.clip(price+np.sign(error_mw)*rng.uniform(4,28,n)-error_mw*0.22+rng.normal(0,7,n),-100,900)
    carbon=np.clip(235-190*wind_cf+28*(demand_shape-0.9)+rng.normal(0,16,n),18,420) # gCO2/kWh synthetic proxy
    return pd.DataFrame({
        "timestamp":ts,"settlement_date":ts.date,"settlement_period":(ts.hour*2+ts.minute//30+1),
        "wind_speed_ms":wind_speed,"forecast_wind_speed_ms":forecast_speed,
        "gross_wind_mw":gross,"actual_wind_mw":actual,"forecast_wind_mw":forecast,
        "availability_pct":availability,"market_index_price_gbp_mwh":price,
        "system_price_gbp_mwh":system,"carbon_intensity_gco2_kwh":carbon,
        "data_classification":"synthetic deterministic demonstration series",
    })

def _dispatch_row(strategy,row,cfg,soc,price_q_low,price_q_high):
    """Return charge_mw, discharge_mw, charge_from_curtailment_mw for one interval."""
    if strategy in ("merchant_wind","cfd_wind") or cfg.battery_power_mw<=0:
        return 0.0,0.0,0.0
    dt=cfg.dt_hours; eta=np.sqrt(cfg.battery_round_trip_efficiency)
    max_charge=min(cfg.battery_power_mw,(cfg.soc_max_mwh-soc)/(eta*dt))
    max_discharge=min(cfg.battery_power_mw,(soc-cfg.soc_min_mwh)*eta/dt)
    excess=max(0.0,row.actual_wind_mw-cfg.export_limit_mw)
    price=row.market_index_price_gbp_mwh
    error=row.actual_wind_mw-row.forecast_wind_mw
    charge=discharge=0.0
    if strategy=="battery_arbitrage":
        if price<=price_q_low: charge=max_charge
        elif price>=price_q_high: discharge=max_discharge
    elif strategy=="curtailment_capture":
        if excess>0 or price<0: charge=min(max_charge,max(excess, cfg.battery_power_mw if price<0 else 0))
        elif price>=price_q_high: discharge=max_discharge
    elif strategy=="imbalance_mitigation":
        if error>4: charge=min(max_charge,error)
        elif error<-4: discharge=min(max_discharge,-error)
        elif price>=price_q_high: discharge=max_discharge*0.7
    elif strategy=="combined_value_stack":
        # Transparent rule-based score using only current/forecast-known signals and
        # precomputed within-sample price quantiles as a screening proxy for a price forecast.
        charge_score=(price_q_low-price)/38 + excess/14 + max(error,0)/70 + (1.2 if price<0 else 0)
        discharge_score=(price-price_q_high)/38 + max(-error,0)/70
        if charge_score>0.22 and charge_score>=discharge_score:
            charge=max_charge*min(1,charge_score)
        elif discharge_score>0.18:
            discharge=max_discharge*min(1,discharge_score)
    elif strategy=="perfect_foresight":
        raise ValueError("perfect foresight is handled by optimiser.perfect_foresight_dispatch")
    charge=max(0.0,min(charge,max_charge)); discharge=max(0.0,min(discharge,max_discharge))
    if charge>0 and discharge>0:
        if charge>=discharge: discharge=0
        else: charge=0
    from_curt=min(charge,excess)
    if not cfg.allow_grid_charging:
        # Only curtailed/otherwise-exported wind may charge; exported-wind charging is
        # still wind-sourced, so cap by actual wind rather than excess alone.
        charge=min(charge,row.actual_wind_mw)
        from_curt=min(charge,excess)
    return charge,discharge,from_curt

def simulate_strategy(series,strategy,cfg=SiteConfig(),dispatch_override=None):
    if strategy not in STRATEGIES: raise ValueError(strategy)
    df=series.copy(); dt=cfg.dt_hours; eta=np.sqrt(cfg.battery_round_trip_efficiency)
    prices=df.market_index_price_gbp_mwh
    q_low,q_high=prices.quantile(0.28),prices.quantile(0.72)
    soc=cfg.soc_start_mwh; rows=[]
    for i,row in enumerate(df.itertuples(index=False)):
        if dispatch_override is not None:
            charge,discharge=float(dispatch_override[i,0]),float(dispatch_override[i,1])
            excess=max(0.0,row.actual_wind_mw-cfg.export_limit_mw); from_curt=min(charge,excess)
        else:
            charge,discharge,from_curt=_dispatch_row(strategy,row,cfg,soc,q_low,q_high)
        # Enforce SOC/power/export constraints centrally.
        charge=min(max(charge,0),cfg.battery_power_mw,(cfg.soc_max_mwh-soc)/(eta*dt))
        discharge=min(max(discharge,0),cfg.battery_power_mw,(soc-cfg.soc_min_mwh)*eta/dt)
        # Discharge cannot breach export limit when wind already fills it.
        discharge=min(discharge,max(0.0,cfg.export_limit_mw-row.actual_wind_mw+charge))
        from_curt=min(from_curt,charge,max(0.0,row.actual_wind_mw-cfg.export_limit_mw))
        soc_next=np.clip(soc+charge*dt*eta-discharge*dt/eta,cfg.soc_min_mwh,cfg.soc_max_mwh)
        wind_export=min(row.actual_wind_mw,cfg.export_limit_mw)
        # Charging from exported wind/grid reduces net export; charging from curtailed wind does not.
        net_export=np.clip(wind_export-(charge-from_curt)+discharge,-cfg.battery_power_mw,cfg.export_limit_mw)
        curtailed=max(0.0,row.actual_wind_mw-cfg.export_limit_mw-from_curt)
        contract_mw=min(row.forecast_wind_mw,cfg.export_limit_mw)
        imbalance_mwh=(wind_export-contract_mw)*dt
        merchant_revenue=net_export*dt*row.market_index_price_gbp_mwh
        imbalance_revenue=imbalance_mwh*(row.system_price_gbp_mwh-row.market_index_price_gbp_mwh)
        cfd_revenue=0.0
        if strategy=="cfd_wind":
            ref=row.market_index_price_gbp_mwh
            if not (cfg.cfd_negative_price_suspension and ref<0):
                cfd_revenue=(cfg.cfd_strike_gbp_mwh-ref)*wind_export*dt
        degradation=(charge+discharge)*dt*cfg.degradation_cost_gbp_mwh_throughput
        rows.append({
            "strategy":strategy,"strategy_name":STRATEGIES[strategy],"timestamp":row.timestamp,
            "settlement_date":row.settlement_date,"settlement_period":row.settlement_period,
            "wind_speed_ms":row.wind_speed_ms,"forecast_wind_speed_ms":row.forecast_wind_speed_ms,
            "actual_wind_mw":row.actual_wind_mw,"forecast_wind_mw":row.forecast_wind_mw,
            "availability_pct":row.availability_pct,"market_index_price_gbp_mwh":row.market_index_price_gbp_mwh,
            "system_price_gbp_mwh":row.system_price_gbp_mwh,"carbon_intensity_gco2_kwh":row.carbon_intensity_gco2_kwh,
            "charge_mw":charge,"discharge_mw":discharge,"charge_from_curtailment_mw":from_curt,
            "soc_mwh":soc_next,"soc_pct":100*soc_next/cfg.battery_energy_mwh if cfg.battery_energy_mwh else 0,
            "wind_export_mw":wind_export,"net_export_mw":net_export,"curtailed_mw":curtailed,
            "contract_mw":contract_mw,"imbalance_mwh":imbalance_mwh,
            "merchant_revenue_gbp":merchant_revenue,"cfd_revenue_gbp":cfd_revenue,
            "imbalance_revenue_gbp":imbalance_revenue,"degradation_cost_gbp":degradation,
            "net_revenue_gbp":merchant_revenue+cfd_revenue+imbalance_revenue-degradation,
        })
        soc=soc_next
    return pd.DataFrame(rows)

def simulate_all(cfg=SiteConfig(),series=None):
    from .optimiser import perfect_foresight_dispatch
    series=generate_market_series(cfg) if series is None else series
    frames=[]
    for strategy in STRATEGIES:
        if strategy=="perfect_foresight":
            dispatch=perfect_foresight_dispatch(series,cfg)
            frames.append(simulate_strategy(series,strategy,cfg,dispatch_override=dispatch))
        else:
            frames.append(simulate_strategy(series,strategy,cfg))
    return series,pd.concat(frames,ignore_index=True)
