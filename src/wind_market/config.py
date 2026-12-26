from dataclasses import dataclass

@dataclass(frozen=True)
class SiteConfig:
    wind_capacity_mw: float = 100.0
    turbine_count: int = 20
    turbine_rating_mw: float = 5.0
    battery_power_mw: float = 20.0
    battery_energy_mwh: float = 40.0
    export_limit_mw: float = 80.0
    days: int = 30
    interval_minutes: int = 30
    start: str = "2026-11-01"
    seed: int = 42
    cut_in_ms: float = 3.0
    rated_ms: float = 12.0
    cut_out_ms: float = 25.0
    wake_loss_pct: float = 7.0
    electrical_loss_pct: float = 2.0
    base_availability_pct: float = 97.0
    forecast_error_pct: float = 12.0
    price_level_gbp_mwh: float = 85.0
    price_volatility: float = 1.0
    cfd_strike_gbp_mwh: float = 82.0  # current-price screening input, not AR6 2012 price
    cfd_negative_price_suspension: bool = True
    battery_round_trip_efficiency: float = 0.88
    soc_min_pct: float = 10.0
    soc_max_pct: float = 90.0
    soc_start_pct: float = 50.0
    degradation_cost_gbp_mwh_throughput: float = 12.0
    carbon_factor_tco2e_mwh: float = 0.13096  # DESNZ 2026 electricity factor, t/MWh numerically
    allow_grid_charging: bool = True

    @property
    def dt_hours(self): return self.interval_minutes/60.0
    @property
    def soc_min_mwh(self): return self.battery_energy_mwh*self.soc_min_pct/100
    @property
    def soc_max_mwh(self): return self.battery_energy_mwh*self.soc_max_pct/100
    @property
    def soc_start_mwh(self): return self.battery_energy_mwh*self.soc_start_pct/100

STRATEGIES = {
    "merchant_wind": "Merchant wind only",
    "cfd_wind": "CfD-supported wind",
    "battery_arbitrage": "Wind + battery price arbitrage",
    "curtailment_capture": "Wind + battery curtailment capture",
    "imbalance_mitigation": "Wind + battery forecast-error mitigation",
    "combined_value_stack": "Combined optimisation / value stacking",
    "perfect_foresight": "Perfect-foresight upper bound (not tradable)",
}
