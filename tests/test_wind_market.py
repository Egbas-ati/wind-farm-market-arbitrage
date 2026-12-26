import sys, tempfile, unittest
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from dataclasses import replace
from wind_market.analytics import strategy_kpis,daily_kpis,forecast_metrics,sensitivity_analysis,monte_carlo
from wind_market.config import SiteConfig,STRATEGIES
from wind_market.data_sources import parse_elexon_market_index,parse_elexon_system_prices,parse_carbon_intensity,parse_neso_ckan_records
from wind_market.database import build_database,named_queries,run_query,qa_checks
from wind_market.optimiser import perfect_foresight_dispatch
from wind_market.reporting import write_excel,write_pdf
from wind_market.simulation import turbine_power_mw,generate_market_series,simulate_strategy,simulate_all

CFG=replace(SiteConfig(),days=7)
SERIES=generate_market_series(CFG)
_,RESULTS=simulate_all(CFG,SERIES)
KPIS=strategy_kpis(RESULTS,CFG)

class TestWindMarket(unittest.TestCase):
    def test_power_curve_cut_in(self): self.assertEqual(turbine_power_mw([2.9],CFG)[0],0)
    def test_power_curve_rated(self): self.assertAlmostEqual(turbine_power_mw([12],CFG)[0],100)
    def test_power_curve_cut_out(self): self.assertEqual(turbine_power_mw([25],CFG)[0],0)
    def test_power_curve_monotonic_midrange(self):
        p=turbine_power_mw([4,6,8,10,12],CFG); self.assertTrue(np.all(np.diff(p)>0))
    def test_series_length(self): self.assertEqual(len(SERIES),7*48)
    def test_series_deterministic(self): pd.testing.assert_frame_equal(SERIES,generate_market_series(CFG))
    def test_all_strategies_present(self): self.assertEqual(set(RESULTS.strategy),set(STRATEGIES))
    def test_soc_bounds(self): self.assertTrue(RESULTS.soc_pct.between(9.999,90.001).all())
    def test_export_limit(self): self.assertLessEqual(RESULTS.net_export_mw.max(),CFG.export_limit_mw+1e-6)
    def test_battery_power_limit(self):
        self.assertLessEqual(RESULTS.charge_mw.max(),CFG.battery_power_mw+1e-6)
        self.assertLessEqual(RESULTS.discharge_mw.max(),CFG.battery_power_mw+1e-6)
    def test_no_simultaneous_charge_discharge(self): self.assertFalse(((RESULTS.charge_mw>0)&(RESULTS.discharge_mw>0)).any())
    def test_energy_balance_generation(self):
        g=RESULTS[RESULTS.strategy=="merchant_wind"]
        self.assertAlmostEqual((g.wind_export_mw+g.curtailed_mw).sum(),g.actual_wind_mw.sum(),places=6)
    def test_capture_price_identity(self):
        g=RESULTS[RESULTS.strategy=="merchant_wind"]
        expected=(g.wind_export_mw*g.market_index_price_gbp_mwh).sum()/g.wind_export_mw.sum()
        self.assertAlmostEqual(KPIS.iloc[0].capture_price_gbp_mwh,expected)
    def test_cfd_revenue_positive_default(self): self.assertGreater(KPIS[KPIS.strategy=="cfd_wind"].iloc[0].cfd_revenue_gbp,0)
    def test_cfd_negative_suspension(self):
        cfg=replace(CFG,cfd_negative_price_suspension=True); g=simulate_strategy(SERIES,"cfd_wind",cfg)
        neg=g[g.market_index_price_gbp_mwh<0]; self.assertTrue((neg.cfd_revenue_gbp==0).all())
    def test_imbalance_identity(self):
        g=RESULTS[RESULTS.strategy=="merchant_wind"]
        expected=(g.imbalance_mwh*(g.system_price_gbp_mwh-g.market_index_price_gbp_mwh)).sum()
        self.assertAlmostEqual(g.imbalance_revenue_gbp.sum(),expected)
    def test_forecast_metrics(self):
        m=forecast_metrics(RESULTS[RESULTS.strategy=="merchant_wind"]); self.assertGreaterEqual(m["rmse_mw"],m["mae_mw"])
    def test_perfect_foresight_not_worse_than_combined(self):
        pf=KPIS[KPIS.strategy=="perfect_foresight"].iloc[0].net_revenue_gbp
        comb=KPIS[KPIS.strategy=="combined_value_stack"].iloc[0].net_revenue_gbp
        self.assertGreaterEqual(pf,comb-1)  # discretisation tolerance
    def test_perfect_foresight_dispatch_shape(self):
        d=perfect_foresight_dispatch(SERIES.head(48),CFG); self.assertEqual(d.shape,(48,2))
    def test_daily_kpis_rows(self): self.assertEqual(len(daily_kpis(RESULTS,CFG)),7*7)
    def test_sql_schema_queries_qa(self):
        with tempfile.TemporaryDirectory() as td:
            db=build_database(Path(td)/"test.db",RESULTS,CFG); qa=qa_checks(db)
            self.assertEqual(qa["soc_breaches"],0); self.assertEqual(qa["export_breaches"],0)
            queries=named_queries(); self.assertEqual(len(queries),15)
            for q in queries.values(): self.assertGreaterEqual(len(run_query(db,q)),0)
    def test_parsers(self):
        mid=parse_elexon_market_index({"data":[{"startTime":"2026-01-01T00:00:00Z","price":50,"volume":10}]})
        self.assertEqual(mid.iloc[0].market_index_price_gbp_mwh,50)
        sp=parse_elexon_system_prices({"data":[{"startTime":"2026-01-01T00:00:00Z","systemSellPrice":55,"systemBuyPrice":55}]})
        self.assertEqual(sp.iloc[0].system_sell_price_gbp_mwh,55)
        ci=parse_carbon_intensity({"data":[{"from":"2026-01-01T00:00Z","to":"2026-01-01T00:30Z","intensity":{"forecast":100,"actual":90,"index":"moderate"}}]})
        self.assertEqual(ci.iloc[0].actual_gco2_kwh,90)
        neso=parse_neso_ckan_records({"result":{"records":[{"Datetime_GMT":"2026-01-01","Incentive_forecast":1000}]}})
        self.assertEqual(len(neso),1)
    def test_reports_created(self):
        with tempfile.TemporaryDirectory() as td:
            pdf=write_pdf(Path(td)/"r.pdf",RESULTS,CFG); xlsx=write_excel(Path(td)/"r.xlsx",RESULTS,CFG,include_sensitivity=False)
            self.assertGreater(pdf.stat().st_size,1000); self.assertGreater(xlsx.stat().st_size,1000)
    def test_sensitivity_and_monte_carlo_small(self):
        sens=sensitivity_analysis(replace(CFG,days=3)); self.assertGreaterEqual(len(sens),10)
        raw,summary=monte_carlo(replace(CFG,days=3),runs=2); self.assertEqual(len(summary),7)

if __name__=="__main__": unittest.main()
