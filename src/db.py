import duckdb
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def run_query(query_id):
    sql_path = ROOT / "sql" / f"{query_id}.sql"
    query = sql_path.read_text()

    with duckdb.connect(
        str(ROOT / "data" / "commercepulse.duckdb"),
        read_only=True
    ) as db:
        return db.execute(query).fetchdf()

if __name__ == "__main__":
    result = run_query(sys.argv[1])
    print(result.to_string(index=False))