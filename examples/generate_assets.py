import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from wind_market.analytics import strategy_kpis
from wind_market.simulation import simulate_all
root=Path(__file__).resolve().parents[1]; assets=root/"assets"; assets.mkdir(exist_ok=True)
_,res=simulate_all(); k=strategy_kpis(res)
# Hero SVG fallback (illustrative, GitHub-safe)
(assets/"wind_farm_market_hero.svg").write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f59e0b"/><stop offset=".55" stop-color="#fde68a"/><stop offset="1" stop-color="#bae6fd"/></linearGradient>
<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0e7490"/><stop offset="1" stop-color="#164e63"/></linearGradient></defs>
<rect width="1600" height="560" fill="url(#sky)"/><rect y="520" width="1600" height="380" fill="url(#sea)"/>
<circle cx="180" cy="470" r="70" fill="#fff7ed" opacity=".9"/>
<g stroke="#f8fafc" stroke-width="10" stroke-linecap="round" fill="none">
<g transform="translate(300 620)"><path d="M0 0V-260M0-260L-95-330M0-260L105-315M0-260L15-150"/></g>
<g transform="translate(560 600) scale(.82)"><path d="M0 0V-260M0-260L-95-330M0-260L105-315M0-260L15-150"/></g>
<g transform="translate(790 585) scale(.66)"><path d="M0 0V-260M0-260L-95-330M0-260L105-315M0-260L15-150"/></g>
<g transform="translate(990 570) scale(.52)"><path d="M0 0V-260M0-260L-95-330M0-260L105-315M0-260L15-150"/></g></g>
<path d="M1120 900 L1600 560 L1600 900Z" fill="#365314" opacity=".9"/>
<g fill="#f8fafc"><rect x="1260" y="690" width="180" height="42" rx="6"/><rect x="1260" y="745" width="180" height="42" rx="6"/><rect x="1260" y="800" width="180" height="42" rx="6"/></g>
<text x="70" y="95" font-family="Arial" font-size="54" font-weight="700" fill="#082f49">UK Wind Farm &amp; Market Arbitrage</text>
<text x="72" y="145" font-family="Arial" font-size="28" fill="#164e63">100 MW offshore wind • 20 MW / 40 MWh battery • capture price • CfD • imbalance</text>
</svg>''')
# Animated flow
(assets/"market_energy_flow_animated.svg").write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="520" viewBox="0 0 1400 520">
<style>.box{fill:#ecfeff;stroke:#0e7490;stroke-width:3;rx:18}.t{font-family:Arial;font-size:28;font-weight:700;fill:#164e63}.s{font-family:Arial;font-size:20;fill:#334155}.flow{stroke:#f59e0b;stroke-width:7;fill:none;stroke-dasharray:16 12;animation:dash 1.2s linear infinite}@keyframes dash{to{stroke-dashoffset:-56}}</style>
<rect width="1400" height="520" fill="#f8fafc"/>
<g><rect class="box" x="60" y="170" width="260" height="150"/><text class="t" x="105" y="230">Wind farm</text><text class="s" x="105" y="270">forecast vs actual</text></g>
<g><rect class="box" x="430" y="70" width="260" height="130"/><text class="t" x="480" y="125">Battery EMS</text><text class="s" x="480" y="162">arbitrage + reserve</text></g>
<g><rect class="box" x="430" y="320" width="260" height="130"/><text class="t" x="465" y="375">Curtailment</text><text class="s" x="465" y="412">export limit</text></g>
<g><rect class="box" x="820" y="170" width="260" height="150"/><text class="t" x="865" y="230">GB market</text><text class="s" x="865" y="270">MID • system price</text></g>
<g><rect class="box" x="1160" y="170" width="200" height="150"/><text class="t" x="1195" y="230">Revenue</text><text class="s" x="1195" y="270">capture + CfD</text></g>
<path class="flow" d="M320 220 C380 180 390 150 430 140"/><path class="flow" d="M690 140 C760 160 790 200 820 230"/>
<path class="flow" d="M320 285 C380 340 390 365 430 380"/><path class="flow" d="M320 245 H820"/><path class="flow" d="M1080 245 H1160"/>
</svg>''')
# Results SVG from calculated KPIs
maxv=max(abs(k.incremental_vs_merchant_gbp).max(),1); bars=[]
for i,r in enumerate(k.itertuples()):
    w=620*abs(r.incremental_vs_merchant_gbp)/maxv; x=430 if r.incremental_vs_merchant_gbp>=0 else 430-w; y=90+i*72
    bars.append(f'<text x="35" y="{y+28}" font-family="Arial" font-size="19">{r.strategy_name}</text><rect x="{x}" y="{y}" width="{w}" height="38" fill="#0f766e"/><text x="{x+w+12}" y="{y+27}" font-family="Arial" font-size="19">£{r.incremental_vs_merchant_gbp:,.0f}</text>')
(assets/"default_strategy_results.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="650" viewBox="0 0 1400 650"><rect width="1400" height="650" fill="white"/><text x="35" y="48" font-family="Arial" font-size="32" font-weight="700">Incremental net revenue vs merchant wind (30 days)</text>{"".join(bars)}</svg>')
# Power BI blueprint SVG
pages=["Executive","Wind Performance","Market Prices & Capture","Battery Arbitrage","Forecast & Imbalance","Curtailment & Carbon"]
cards=[]
for i,p in enumerate(pages):
    x=60+(i%3)*430; y=110+(i//3)*230
    cards.append(f'<rect x="{x}" y="{y}" width="380" height="180" rx="18" fill="#ecfeff" stroke="#0e7490" stroke-width="3"/><text x="{x+28}" y="{y+58}" font-family="Arial" font-size="27" font-weight="700" fill="#164e63">{p}</text><rect x="{x+28}" y="{y+88}" width="140" height="48" fill="#bae6fd"/><rect x="{x+190}" y="{y+88}" width="140" height="48" fill="#fde68a"/>')
(assets/"powerbi_dashboard_blueprint.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="700" viewBox="0 0 1400 700"><rect width="1400" height="700" fill="#f8fafc"/><text x="60" y="65" font-family="Arial" font-size="38" font-weight="700" fill="#082f49">Power BI dashboard blueprint</text>{"".join(cards)}</svg>')
print(k[["strategy","net_revenue_gbp","incremental_vs_merchant_gbp"]].to_string(index=False))
