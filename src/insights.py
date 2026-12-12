from query_registry import QUERY_REGISTRY
import os
import json
import sys
import time

from pathlib import Path
from dotenv import load_dotenv
from google import genai

from evidence import collect_evidence
from schemas import InsightReport


ROOT = Path(__file__).resolve().parents[1]

MODEL = "gemini-3.1-flash-lite"
TEMPERATURE = 0.2

load_dotenv(ROOT / ".env")


# Shared instructions for a fair comparison
COMMON_RULES = """
Output conventions:

- category: use the relevant category, or "All".
- metric: CTR, CVR, orders, or revenue.
- segment_a and segment_b: exact labels from SQL.
- CTR and CVR values must be decimals, not percentages.
- lift means relative change:
  (value_a - value_b) / value_b.
- A lift of 0.25 means a 25% increase.
- For queries with avg_orders, the orders metric
  refers to average orders per content.
- For other queries, orders refers to total_orders.
- revenue refers to total_revenue.
- Each insight compares two distinct segments
  within one SQL query.
- Return an empty insights list if necessary.
"""


def generate_insights(version="v1"):

    if version not in ("v1", "v2"):
        raise ValueError("Version must be v1 or v2")

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY not found")

    start = time.perf_counter()

    evidence = collect_evidence()

    prompt_path = ROOT / "prompts" / f"insight_{version}.md"
    instructions = prompt_path.read_text(encoding="utf-8")

    full_prompt = (
        instructions
        + "\n\n"
        + COMMON_RULES
        + "\n\nQUERY METADATA:\n"
        + json.dumps(QUERY_REGISTRY, ensure_ascii=False, indent=2)
        + "\n\nSQL EVIDENCE:\n"
        + json.dumps(evidence, ensure_ascii=False, indent=2)
    )

    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=MODEL,
        contents=full_prompt,
        config={
            "temperature": TEMPERATURE,
            "response_mime_type": "application/json",
            "response_json_schema":
                InsightReport.model_json_schema()
        }
    )

    report = InsightReport.model_validate_json(response.text)

    elapsed = time.perf_counter() - start

    usage = response.usage_metadata

    result = {
        "prompt_version": version,
        "model": MODEL,
        "temperature": TEMPERATURE,
        "runtime_sec": round(elapsed, 3),

        "input_tokens": (
            usage.prompt_token_count if usage else None
        ),

        "output_tokens": (
            usage.candidates_token_count if usage else None
        ),

        "total_tokens": (
            usage.total_token_count if usage else None
        ),

        "insights": [
            item.model_dump()
            for item in report.insights
        ]
    }

    return result


def save_report(report, filename):

    output_path = ROOT / "results" / filename
    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print(f"Saved: {output_path}")


if __name__ == "__main__":

    version = sys.argv[1] if len(sys.argv) > 1 else "v1"

    report = generate_insights(version)

    print(json.dumps(report, indent=2, ensure_ascii=False))

    save_report(
        report,
        f"insights_{version}.json"
    )
