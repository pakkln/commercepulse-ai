
import json
from db import run_query
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def collect_evidence():
    evidence = {}

    for path in sorted((ROOT / "sql").glob("*.sql")):
        query_id = path.stem
        df = run_query(query_id)

        evidence[query_id] = json.loads(
            df.to_json(orient="records")
        )

    return evidence


if __name__ == "__main__":
    evidence = collect_evidence()

    print(json.dumps(evidence, indent=2))
    print(f"\nCollected {len(evidence)} SQL queries")
