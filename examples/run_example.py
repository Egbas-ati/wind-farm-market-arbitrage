import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from wind_market.analytics import strategy_kpis,daily_kpis
from wind_market.simulation import simulate_all
root=Path(__file__).resolve().parents[1]
series,results=simulate_all(); kpis=strategy_kpis(results)
(root/"sample_data").mkdir(exist_ok=True)
kpis.to_csv(root/"sample_data"/"strategy_kpis.csv",index=False)
daily_kpis(results).to_csv(root/"sample_data"/"daily_kpis.csv",index=False)
results[results.strategy=="combined_value_stack"].to_csv(root/"sample_data"/"combined_value_stack_half_hourly.csv",index=False)
print(kpis[["strategy_name","generation_mwh","capacity_factor_pct","capture_price_gbp_mwh","curtailed_mwh","net_revenue_gbp","incremental_vs_merchant_gbp"]].round(2).to_string(index=False))
