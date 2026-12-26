import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from wind_market.database import build_database,qa_checks,named_queries,run_query
from wind_market.simulation import simulate_all
root=Path(__file__).resolve().parents[1]; _,results=simulate_all()
db=build_database(root/"sample_data"/"wind_market.db",results)
print("Database:",db); print("QA:",qa_checks(db))
for name,q in named_queries().items():
    df=run_query(db,q); print(name,len(df),"rows")
