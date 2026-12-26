import numpy as np
from .config import SiteConfig

def perfect_foresight_dispatch(series,cfg=SiteConfig(),soc_step_mwh=1.0,action_step_mw=5.0):
    """Dynamic-programming upper bound using actual future prices/wind.

    Maximises incremental battery value only: discharge revenue minus charging
    opportunity/grid cost minus degradation. Charging from otherwise-curtailed
    wind has zero opportunity cost. This is deliberately not a tradable strategy.
    """
    dt=cfg.dt_hours; eta=np.sqrt(cfg.battery_round_trip_efficiency)
    soc_levels=np.arange(cfg.soc_min_mwh,cfg.soc_max_mwh+1e-9,soc_step_mwh)
    if soc_levels[-1]<cfg.soc_max_mwh: soc_levels=np.append(soc_levels,cfg.soc_max_mwh)
    actions=np.arange(-cfg.battery_power_mw,cfg.battery_power_mw+1e-9,action_step_mw) # +discharge, -charge
    n=len(series); ns=len(soc_levels)
    value=np.full(ns,-1e18); start_idx=int(np.argmin(np.abs(soc_levels-cfg.soc_start_mwh))); value[start_idx]=0
    # Store predecessor/action for each time/state.
    prev=np.full((n,ns),-1,dtype=np.int16); chosen=np.zeros((n,ns),dtype=np.float32)
    prices=series.market_index_price_gbp_mwh.to_numpy(); wind=series.actual_wind_mw.to_numpy()
    for i in range(n):
        new=np.full(ns,-1e18); excess=max(0.0,wind[i]-cfg.export_limit_mw)
        for si,soc in enumerate(soc_levels):
            if value[si]<-1e17: continue
            for a in actions:
                charge=max(0.0,-a); discharge=max(0.0,a)
                if discharge>max(0.0,cfg.export_limit_mw-wind[i]+charge): continue
                soc_next=soc+charge*dt*eta-discharge*dt/eta
                if soc_next<cfg.soc_min_mwh-1e-9 or soc_next>cfg.soc_max_mwh+1e-9: continue
                ni=int(np.argmin(np.abs(soc_levels-soc_next)))
                from_curt=min(charge,excess)
                cash=(discharge-(charge-from_curt))*dt*prices[i]-(charge+discharge)*dt*cfg.degradation_cost_gbp_mwh_throughput
                cand=value[si]+cash
                if cand>new[ni]:
                    new[ni]=cand; prev[i,ni]=si; chosen[i,ni]=a
        value=new
    # Prefer ending near start SOC; small penalty avoids free terminal energy.
    terminal=value-2.0*np.abs(soc_levels-cfg.soc_start_mwh)
    state=int(np.argmax(terminal)); dispatch=np.zeros((n,2))
    for i in range(n-1,-1,-1):
        a=float(chosen[i,state]); dispatch[i]=[max(0,-a),max(0,a)]; state=int(prev[i,state])
        if state<0 and i>0: state=start_idx
    return dispatch
