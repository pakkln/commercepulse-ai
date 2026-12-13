
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
TIME_REDUCTION_LABEL = "Observed time reduction (illustrative, single run per workflow, excludes automated review)"


def load(path):
    return json.loads(
        (RESULTS / path).read_text(encoding="utf-8")
    )


def save(filename, content):
    (RESULTS / filename).write_text(
        content, encoding="utf-8"
    )
    print(f"Created results/{filename}")


def export_insights():

    data = load("efficiency/benchmark_checked.json")

    lines = [
        "# Campaign Performance Review",
        "",
        "Generated from synthetic campaign data.",
        "",
        f"- Total claims: {data['total_claims']}",
        f"- Verified claims: {data['verified_claims']}",
        f"- Numeric accuracy: {data['numeric_accuracy']:.2%}",
        f"- Structured grounding: {data['grounding_rate']:.2%}",
        ""
    ]

    for index, item in enumerate(
        data["checked_claims"], start=1
    ):

        claim = item["claim"]

        lines.extend([
            f"## Insight {index}",
            "",
            f"- Category: {claim['category']}",
            f"- Metric: {claim['metric']}",
            f"- Comparison: {claim['segment_a']} vs {claim['segment_b']}",
            f"- Value A: {claim['value_a']}",
            f"- Value B: {claim['value_b']}",
            f"- Relative lift: {claim['lift']:.2%}",
            f"- Query ID: `{claim['query_id']}`",
            f"- Verified: {item['verified']}",
            ""
        ])

        for warning in item["warnings"]:
            lines.append(f"- Warning: {warning}")

        for error in item["errors"]:
            lines.append(f"- Error: {error}")

        lines.append("")

    save("sample_report.md", "\n".join(lines))


def export_brief():

    data = load("efficiency/benchmark_brief.json")

    lines = [
        "# Next-Campaign Marketing Brief",
        "",
        "Synthetic-data prototype for platform-level marketing teams.",
        "",
        f"Structural validation: {data['validation_pass']}",
        "",
        "Human review is required before execution.",
        ""
    ]

    fields = [
        ("Objective", "objective"),
        ("Audience hypothesis", "audience"),
        ("Content strategy", "strategy"),
        ("Posting schedule", "schedule"),
        ("Voucher strategy", "voucher_strategy"),
        ("Execution plan", "execution")
    ]

    for brief in data["campaign_briefs"]:

        lines.extend([
            f"## {brief['category']}",
            ""
        ])

        for title, key in fields:

            lines.extend([
                f"### {title}",
                "",
                brief[f"{key}_en"],
                "",
                brief[f"{key}_th"],
                ""
            ])

        lines.extend([
            f"- KPI: {brief['kpi']}",
            f"- Supporting insights: {', '.join(brief['insight_ids'])}",
            ""
        ])

    lines.append("## Bilingual Content Hooks")

    for index, hook in enumerate(
        data["hooks"], start=1
    ):

        lines.extend([
            "",
            f"### Hook {index} — {hook['category']}",
            "",
            f"- Format: {hook['format']}",
            f"- Product ID: {hook['product_id']}",
            f"- Voucher ID: {hook['voucher_id']}",
            f"- Supporting insight: {hook['insight_id']}",
            f"- Hook EN: {hook['hook_en']}",
            f"- Hook TH: {hook['hook_th']}",
            f"- CTA EN: {hook['cta_en']}",
            f"- CTA TH: {hook['cta_th']}"
        ])

    lines.extend(["", "## Supporting Evidence", ""])

    for insight in data["verified_insights"]:
        lines.append(
            f"- {insight['insight_id']}: "
            f"`{insight['query_id']}` — "
            f"{insight['segment_a']} vs "
            f"{insight['segment_b']}, "
            f"{insight['metric']}, "
            f"lift {insight['lift']:.2%}"
        )

    save("sample_brief.md", "\n".join(lines))


def prompt_comparison(original, rescored):
    lines = [
        "| Metric | Original v1 | Original v2 | Corrected v1 | Corrected v2 |",
        "|---|---:|---:|---:|---:|"
    ]
    groups = [
        summary[version]["mean_metrics"]
        for summary in (original, rescored)
        for version in ("v1", "v2")
    ]
    metrics = [
        ("M1 — Verified pattern recall", "insight_recall", ".2%", ""),
        ("M2 — Decoy claim rate", "false_insight_rate", ".2%", ""),
        ("M3 — Numeric accuracy", "numeric_accuracy", ".2%", ""),
        ("M4 — Structured grounding", "grounding_rate", ".2%", ""),
        ("Mean runtime", "total_runtime_sec", ".3f", " s"),
        ("Mean tokens", "total_tokens", ".0f", "")
    ]
    for label, key, spec, suffix in metrics:
        values = [f"{group[key]:{spec}}{suffix}" for group in groups]
        lines.append("| " + " | ".join([label, *values]) + " |")
    return lines


def dashboard_recall_rows(original, rescored):
    return [
        {
            "Metric": f"M1 — Verified pattern recall ({label} scoring rule)",
            "Result": " / ".join(
                f"{version}: {summary[version]['mean_metrics']['insight_recall']:.2%}"
                for version in ("v1", "v2")
            )
        }
        for label, summary in (("original", original), ("corrected", rescored))
    ]


def criterion_rows(content):

    rows = []
    for criterion, metrics in content["criterion_agreement"].items():
        value = metrics["pearson_correlation"]
        correlation_label = (
            metrics["correlation_note"] if value is None else f"{value:.3f}"
        )
        rows.append((
            criterion,
            f"{content['human_criterion_means'][criterion]:.2f}",
            f"{content['judge_criterion_means'][criterion]:.2f}",
            f"{metrics['exact_match_rate']:.2%}",
            f"{metrics['within_one_point_rate']:.2%}",
            f"{metrics['mean_signed_difference']:+.2f}",
            correlation_label
        ))
    return rows


def export_metrics():

    experiment = load("evaluation/summary.json")
    rescored = load("evaluation_rescored/summary.json")
    content = load("content_evaluation/summary.json")
    corrected_content = load("content_evaluation_v2/summary.json")
    efficiency = load("efficiency/summary.json")

    lines = [
        "# Evaluation Results",
        "",
        "Original scoring rule vs corrected scoring rule (same saved model outputs).",
        "",
        *prompt_comparison(experiment, rescored),
        "",
        "The original rule rejected valid free_shipping versus fixed_off comparisons. "
        "The corrected rule accepts a different baseline for the planted segment when "
        "the direction and structured evidence match.",
        "Re-scoring re-runs the SQL checker, so checker runtime can differ; "
        "model-generation timings and token counts are reused.",
        "",
        "| Content and efficiency metrics | Result |",
        "|---|---:|",
        f"| M5 — Human quality | {content['human_quality_score']:.2f}/5 |",
        f"| M6 — Human-LLM agreement (original average-score rule) | {content['human_llm_agreement']:.2%} |",
        f"| Automated runtime | {efficiency['pipeline_runtime_sec']:.3f} s |",
        f"| Assisted manual runtime | {efficiency['manual_runtime_sec']:.3f} s |",
        f"| {TIME_REDUCTION_LABEL} | {efficiency['time_reduction_percent']:.2f}% |",
        f"| Tokens per benchmark run | {efficiency['total_tokens']:,} |",
        "| API cost | 0 — Gemini free-tier usage |",
        "",
        "## M6 — Per-criterion agreement (same saved scores)",
        "",
        "| Criterion | Human mean | Judge mean | Exact match | Within one point | Judge minus human | Pearson r |",
        "|---|---:|---:|---:|---:|---:|---|",
        *["| " + " | ".join(row) + " |" for row in criterion_rows(corrected_content)],
        "",
        "Positive signed differences indicate judge leniency; constant scores make correlation undefined.",
        "",
        "## Methodology",
        "",
        "- Three runs per insight prompt.",
        "- Twenty bilingual hook samples with one human evaluator.",
        "- Agreement means average scores within one point.",
        "- Decoy claim rate is a query-based proxy.",
        "- Efficiency compares one assisted manual report with one automated run.",
        "- Automated runtime excludes human review.",
        "- All data is synthetic."
    ]

    save("eval_table.md", "\n".join(lines))


if __name__ == "__main__":
    export_insights()
    export_brief()
    export_metrics()
