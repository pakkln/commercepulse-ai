
import json
import math
import sys
import re

from pathlib import Path
from db import run_query
from query_registry import QUERY_REGISTRY


ROOT = Path(__file__).resolve().parents[1]
TOLERANCE = 0.01


def numbers_match(reported, actual):
    """Check numbers within 1% relative error."""

    if not math.isfinite(reported):
        return False

    if not math.isfinite(actual):
        return False

    return math.isclose(
        reported,
        actual,
        rel_tol=0,
        abs_tol=abs(actual) * TOLERANCE
    )


def check_claim(claim, evidence_cache=None):

    if evidence_cache is None:
        evidence_cache = {}

    result = {
        "claim": claim,
        "numeric_pass": False,
        "grounding_pass": False,
        "verified": False,
        "actual_values": None,
        "errors": [],
        "warnings": []
    }

    query_id = claim["query_id"]

    if query_id not in QUERY_REGISTRY:
        result["errors"].append("Unknown query_id")
        return result

    metadata = QUERY_REGISTRY[query_id]

    metric = claim["metric"]
    metric_column = metadata["metrics"].get(metric)
    segment_column = metadata["segment_column"]

    if not metric_column or not segment_column:
        result["errors"].append(
            "Query does not support this comparison"
        )
        return result

    if query_id not in evidence_cache:
        evidence_cache[query_id] = run_query(query_id)

    df = evidence_cache[query_id]

    segment_a = claim["segment_a"]
    segment_b = claim["segment_b"]

    if segment_a == segment_b:
        result["errors"].append(
            "Segments must be different"
        )
        return result

    row_a = df[df[segment_column] == segment_a]
    row_b = df[df[segment_column] == segment_b]

    if len(row_a) != 1 or len(row_b) != 1:
        result["errors"].append(
            "Missing or ambiguous segment"
        )
        return result

    category_correct = (
        claim["category"] == metadata["category"]
    )

    if not category_correct:
        result["errors"].append(
            f"Category mismatch: expected "
            f"{metadata['category']}, "
            f"received {claim['category']}"
        )

    actual_a = float(row_a.iloc[0][metric_column])
    actual_b = float(row_b.iloc[0][metric_column])

    if actual_b == 0:
        result["errors"].append(
            "Cannot calculate lift with zero baseline"
        )
        return result

    actual_lift = (actual_a - actual_b) / actual_b

    result["actual_values"] = {
        "value_a": actual_a,
        "value_b": actual_b,
        "lift": actual_lift
    }

    a_correct = numbers_match(
        claim["value_a"], actual_a
    )

    b_correct = numbers_match(
        claim["value_b"], actual_b
    )

    lift_correct = numbers_match(
        claim["lift"], actual_lift
    )

    if not a_correct:
        result["errors"].append("value_a mismatch")

    if not b_correct:
        result["errors"].append("value_b mismatch")

    if not lift_correct:
        result["errors"].append("lift mismatch")

    result["numeric_pass"] = all([
        a_correct,
        b_correct,
        lift_correct
    ])

    result["grounding_pass"] = category_correct

    risky_words = (
        r"\b(significant|significantly|causes|"
        r"caused|proves|drives|guarantees|"
        r"results in|driving)\b"
    )

    if re.search(
        risky_words,
        claim["claim"],
        flags=re.IGNORECASE
    ):
        result["warnings"].append(
            "Review possible causal or statistical overstatement"
        )

    result["verified"] = (
        result["numeric_pass"]
        and result["grounding_pass"]
    )

    return result


def check_report(report):

    cache = {}

    checked_claims = [
        check_claim(claim, cache)
        for claim in report["insights"]
    ]

    total = len(checked_claims)

    numeric_correct = sum(
        c["numeric_pass"] for c in checked_claims
    )

    grounded = sum(
        c["grounding_pass"] for c in checked_claims
    )

    verified = sum(
        c["verified"] for c in checked_claims
    )

    return {
        "prompt_version": report["prompt_version"],
        "total_claims": total,
        "numeric_correct": numeric_correct,
        "grounded_claims": grounded,
        "verified_claims": verified,

        "numeric_accuracy": (
            numeric_correct / total if total else None
        ),

        "grounding_rate": (
            grounded / total if total else None
        ),

        "verification_rate": (
            verified / total if total else None
        ),

        "checked_claims": checked_claims
    }


if __name__ == "__main__":

    version = sys.argv[1] if len(sys.argv) > 1 else "v1"

    input_path = (
        ROOT / "results" / f"insights_{version}.json"
    )

    report = json.loads(
        input_path.read_text(encoding="utf-8")
    )

    checked = check_report(report)

    output_path = (
        ROOT / "results" / f"checked_{version}.json"
    )

    output_path.write_text(
        json.dumps(
            checked,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print(json.dumps(
        checked,
        indent=2,
        ensure_ascii=False
    ))

    print(f"\nSaved: {output_path}")
