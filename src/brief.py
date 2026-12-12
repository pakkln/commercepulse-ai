
import os
import json
import sys
import time

from pathlib import Path
from collections import Counter
from dotenv import load_dotenv
from google import genai

from catalog import collect_catalog
from schemas import BriefReport
from checker import check_report
from query_registry import QUERY_REGISTRY
from insights import MODEL, save_report


ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")


def collect_verified_insights(checked_report):

    verified = []

    for index, item in enumerate(
        checked_report["checked_claims"], start=1
    ):

        if item["verified"]:

            claim = item["claim"]
            metadata = QUERY_REGISTRY[claim["query_id"]]

            verified.append({
                "insight_id": f"I{index:02d}",
                "category": claim["category"],
                "metric": claim["metric"],
                "metric_column": metadata["metrics"][
                    claim["metric"]
                ],
                "segment_a": claim["segment_a"],
                "segment_b": claim["segment_b"],
                "query_id": claim["query_id"],
                **item["actual_values"]
            })

    return verified


def validate_brief(report, catalog, insights):

    products = {
        p["product_id"]: p
        for p in catalog["products"]
    }

    vouchers = {
        v["voucher_id"]: v
        for v in catalog["vouchers"]
    }

    insight_map = {
        i["insight_id"]: i
        for i in insights
    }

    errors = []

    expected = {"FMCG": 3, "Fashion": 3}

    counts = Counter(
        hook.category for hook in report.hooks
    )

    if counts != expected:
        errors.append("Incorrect hook count")

    brief_counts = Counter(
        brief.category
        for brief in report.campaign_briefs
    )

    if brief_counts != {"FMCG": 1, "Fashion": 1}:
        errors.append("Incorrect campaign brief count")

    for brief in report.campaign_briefs:

        if not brief.insight_ids:
            errors.append(
                f"{brief.category}: missing insight"
            )

        for insight_id in brief.insight_ids:

            insight = insight_map.get(insight_id)

            if not insight:
                errors.append(
                    f"Invalid insight: {insight_id}"
                )

            elif insight["category"] not in (
                brief.category, "All"
            ):
                errors.append(
                    f"Insight category mismatch: {insight_id}"
                )

    for index, hook in enumerate(
        report.hooks, start=1
    ):

        product = products.get(hook.product_id)
        voucher = vouchers.get(hook.voucher_id)
        insight = insight_map.get(hook.insight_id)

        if not product:
            errors.append(
                f"Hook {index}: invalid product"
            )

        elif product["category"] != hook.category:
            errors.append(
                f"Hook {index}: product category mismatch"
            )

        if not voucher:
            errors.append(
                f"Hook {index}: invalid voucher"
            )

        elif voucher["category_scope"] != hook.category:
            errors.append(
                f"Hook {index}: voucher category mismatch"
            )

        if not insight:
            errors.append(
                f"Hook {index}: invalid insight"
            )

        elif insight["category"] not in (
            hook.category, "All"
        ):
            errors.append(
                f"Hook {index}: insight category mismatch"
            )

        if not all([
            hook.hook_en.strip(),
            hook.hook_th.strip(),
            hook.cta_en.strip(),
            hook.cta_th.strip()
        ]):
            errors.append(
                f"Hook {index}: incomplete bilingual content"
            )

    for category in expected:

        formats = {
            hook.format
            for hook in report.hooks
            if hook.category == category
        }

        if formats != {"short_video", "livestream"}:
            errors.append(
                f"{category}: missing content format"
            )

    return errors


def generate_brief(checked_report):

    start = time.perf_counter()

    verified = collect_verified_insights(
        checked_report
    )

    if not verified:
        raise ValueError(
            "No verified insights available"
        )

    catalog = collect_catalog()

    instructions = (
        ROOT / "prompts" / "brief.md"
    ).read_text(encoding="utf-8")

    payload = {
        "verified_insights": verified,
        "catalog": catalog
    }

    full_prompt = (
        instructions
        + "\n\nCAMPAIGN EVIDENCE:\n"
        + json.dumps(
            payload,
            ensure_ascii=False,
            indent=2
        )
    )

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    response = client.models.generate_content(
        model=MODEL,
        contents=full_prompt,
        config={
            "temperature": 0.5,
            "response_mime_type": "application/json",
            "response_json_schema":
                BriefReport.model_json_schema()
        }
    )

    report = BriefReport.model_validate_json(
        response.text
    )

    errors = validate_brief(
        report,
        catalog,
        verified
    )

    usage = response.usage_metadata

    return {
        "model": MODEL,
        "temperature": 0.5,
        "runtime_sec": round(
            time.perf_counter() - start, 3
        ),
        "input_tokens": (
            usage.prompt_token_count if usage else None
        ),
        "output_tokens": (
            usage.candidates_token_count if usage else None
        ),
        "total_tokens": (
            usage.total_token_count if usage else None
        ),
        "verified_insights": verified,
        "validation_pass": not errors,
        "validation_errors": errors,
        **report.model_dump()
    }


if __name__ == "__main__":

    version = sys.argv[1] if len(sys.argv) > 1 else "v2"

    path = (
        ROOT / "results" / f"insights_{version}.json"
    )

    insights = json.loads(
        path.read_text(encoding="utf-8")
    )

    checked = check_report(insights)

    report = generate_brief(checked)

    save_report(
        report,
        f"brief_{version}.json"
    )

    print(json.dumps(
        report,
        indent=2,
        ensure_ascii=False
    ))

    print("\nValidation passed:", report["validation_pass"])
    print("Campaign briefs:", len(report["campaign_briefs"]))
    print("Content hooks:", len(report["hooks"]))
