
import sys
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parent

if not (ROOT / "data" / "commercepulse.duckdb").is_file():
    raise SystemExit("Database missing. Run python data/generate_data.py from the repository root.")

import gradio as gr
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, str(ROOT / "src"))

from db import run_query
from insights import generate_insights
from checker import check_report
from brief import generate_brief
from export_reports import criterion_rows, TIME_REDUCTION_LABEL, dashboard_recall_rows
from dashboard_state import SAVED_MODE, LIVE_MODE, prompt_selector_update


RESULTS = ROOT / "results"


def load_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def percent(value):

    if value is None:
        return "N/A"

    return f"{value * 100:.2f}%"


def campaign_overview():

    data = run_query("q01_funnel").iloc[0]

    return f"""
## Campaign performance

| Metric | Result |
|---|---:|
| Revenue | ฿{data.total_revenue:,.0f} |
| Orders | {data.total_orders:,.0f} |
| Views | {data.total_views:,.0f} |
| Clicks | {data.total_clicks:,.0f} |
| CTR | {percent(data.ctr)} |
| CVR | {percent(data.cvr)} |
| Average order value | ฿{data.aov:,.2f} |
"""


def category_chart():

    df = run_query("q02_category")

    fig, ax = plt.subplots(figsize=(8, 3.8))

    ax.barh(
        df["category"],
        df["total_revenue"],
        color="#EE4D2D"
    )

    ax.invert_yaxis()
    ax.set_xlabel("Revenue (THB)")
    ax.set_title("Campaign Revenue by Category")

    ax.ticklabel_format(
        style="plain",
        axis="x"
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()

    plt.close(fig)

    return fig


def format_insights(checked):

    rows = []

    for item in checked["checked_claims"]:

        claim = item["claim"]

        rows.append({
            "Category": claim["category"],
            "Metric": claim["metric"],
            "Segment A": claim["segment_a"],
            "Segment B": claim["segment_b"],
            "Lift": percent(claim["lift"]),
            "Query ID": claim["query_id"],
            "Numeric": (
                "Pass" if item["numeric_pass"]
                else "Fail"
            ),
            "Grounding": (
                "Pass" if item["grounding_pass"]
                else "Fail"
            ),
            "Status": (
                "Verified" if item["verified"]
                else "Flagged"
            ),
            "Warnings": "; ".join(item["warnings"]),
            "Errors": "; ".join(item["errors"])
        })

    return pd.DataFrame(rows)


def format_briefs(report):

    sections = []

    if not report["validation_pass"]:

        sections.append(
            "## Validation failed\n"
            "Review the following issues before using this output:\n"
            + "\n".join(
                f"- {error}"
                for error in report["validation_errors"]
            )
        )

    for item in report["campaign_briefs"]:

        sections.append(f"""
## {item['category']} Campaign Brief

**Objective**

{item['objective_en']}

{item['objective_th']}

**Target audience hypothesis**

{item['audience_en']}

{item['audience_th']}

**Content strategy**

{item['strategy_en']}

{item['strategy_th']}

**Posting schedule**

{item['schedule_en']}

{item['schedule_th']}

**Voucher strategy**

{item['voucher_strategy_en']}

{item['voucher_strategy_th']}

**Execution plan**

{item['execution_en']}

{item['execution_th']}

**KPI:** {item['kpi']}

**Supporting insights:** {', '.join(item['insight_ids'])}
""")

    return "\n\n---\n\n".join(sections)


def format_hooks(report):

    return pd.DataFrame([
        {
            "Category": hook["category"],
            "Format": hook["format"],
            "Product": hook["product_id"],
            "Voucher": hook["voucher_id"],
            "Evidence": hook["insight_id"],
            "Hook EN": hook["hook_en"],
            "Hook TH": hook["hook_th"],
            "CTA EN": hook["cta_en"],
            "CTA TH": hook["cta_th"]
        }
        for hook in report["hooks"]
    ])


def report_status(checked, report, elapsed):

    status = (
        "Passed" if report["validation_pass"]
        else "Failed — human review required"
    )

    return f"""
### Workflow results

- Generated claims: {checked['total_claims']}
- Verified claims: {checked['verified_claims']}
- Numeric accuracy: {percent(checked['numeric_accuracy'])}
- Structured grounding: {percent(checked['grounding_rate'])}
- Brief validation: {status}
- Pipeline runtime: {elapsed:.3f} seconds

Human review is required before campaign execution.
"""


def run_pipeline(version, mode):

    if mode == SAVED_MODE:

        folder = RESULTS / "efficiency"

        insights = load_json(
            folder / "benchmark_insights.json"
        )

        checked = check_report(insights)

        report = load_json(
            folder / "benchmark_brief.json"
        )

        benchmark = load_json(
            folder / "automated.json"
        )

        elapsed = benchmark["pipeline_runtime_sec"]

        source = (
            "Saved benchmark — Prompt v1. "
            "The prompt selector applies only to live runs."
        )

    else:

        start = time.perf_counter()

        try:

            insights = generate_insights(version)
            checked = check_report(insights)
            report = generate_brief(checked)

        except Exception as error:

            raise gr.Error(
                f"Pipeline failed ({type(error).__name__}). "
                "Check your API configuration, quota and service availability. "
                "Use the saved benchmark for an offline demonstration."
            ) from error

        elapsed = time.perf_counter() - start

        source = f"Live generation — Prompt {version}"

    return (
        source + "\n\n" + report_status(
            checked, report, elapsed
        ),
        format_insights(checked),
        checked,
        format_briefs(report),
        format_hooks(report),
        report["verified_insights"]
    )


def evaluation_table():

    experiment = load_json(
        RESULTS / "evaluation" / "summary.json"
    )

    rescored = load_json(
        RESULTS / "evaluation_rescored" / "summary.json"
    )

    content = load_json(
        RESULTS / "content_evaluation" / "summary.json"
    )

    corrected_content = load_json(
        RESULTS / "content_evaluation_v2" / "summary.json"
    )

    efficiency = load_json(
        RESULTS / "efficiency" / "summary.json"
    )

    v1 = experiment["v1"]["mean_metrics"]
    v2 = experiment["v2"]["mean_metrics"]

    return pd.DataFrame([
        *dashboard_recall_rows(experiment, rescored),
        {
            "Metric": "M2 — Decoy claim rate",
            "Result": (
                f"v1: {percent(v1['false_insight_rate'])} / "
                f"v2: {percent(v2['false_insight_rate'])}"
            )
        },
        {
            "Metric": "M3 — Numeric accuracy",
            "Result": (
                f"v1: {percent(v1['numeric_accuracy'])} / "
                f"v2: {percent(v2['numeric_accuracy'])}"
            )
        },
        {
            "Metric": "M4 — Structured grounding",
            "Result": (
                f"v1: {percent(v1['grounding_rate'])} / "
                f"v2: {percent(v2['grounding_rate'])}"
            )
        },
        {
            "Metric": "M5 — Human quality score",
            "Result": (
                f"{content['human_quality_score']:.2f}/5"
            )
        },
        {
            "Metric": "M6 — Original average-score agreement",
            "Result": percent(
                content["human_llm_agreement"]
            )
        },
        *[
            {
                "Metric": f"M6 — {criterion} (per criterion)",
                "Result": (
                    f"Human {human}/5; judge {judge}/5; exact {exact}; "
                    f"within 1 point {within}; judge minus human {bias}; r: {corr}"
                )
            }
            for criterion, human, judge, exact, within, bias, corr
            in criterion_rows(corrected_content)
        ],
        {
            "Metric": "M7 — Automated runtime",
            "Result": (
                f"{efficiency['pipeline_runtime_sec']:.3f} s"
            )
        },
        {
            "Metric": "M7 — Assisted manual runtime",
            "Result": (
                f"{efficiency['manual_runtime_sec']:.3f} s"
            )
        },
        {
            "Metric": f"M7 — {TIME_REDUCTION_LABEL}",
            "Result": (
                f"{efficiency['time_reduction_percent']:.2f}%"
            )
        },
        {
            "Metric": "M7 — Token usage",
            "Result": (
                f"{efficiency['total_tokens']:,} tokens"
            )
        },
        {
            "Metric": "M7 — API cost",
            "Result": "Free-tier billing"
        }
    ])


def quality_chart():

    data = load_json(
        RESULTS / "content_evaluation" / "summary.json"
    )

    criteria = [
        "factual",
        "alignment",
        "natural_thai",
        "actionability"
    ]

    labels = [
        "Factual",
        "Alignment",
        "Natural Thai",
        "Actionability"
    ]

    human = [
        data["human_criterion_means"][c]
        for c in criteria
    ]

    judge = [
        data["judge_criterion_means"][c]
        for c in criteria
    ]

    x = list(range(len(criteria)))

    fig, ax = plt.subplots(figsize=(8, 4))

    ax.bar(
        [i - 0.18 for i in x],
        human,
        width=0.36,
        label="Human",
        color="#EE4D2D"
    )

    ax.bar(
        [i + 0.18 for i in x],
        judge,
        width=0.36,
        label="Gemini",
        color="#94A3B8"
    )

    ax.set_xticks(x, labels)
    ax.set_ylim(0, 5.5)
    ax.set_ylabel("Score / 5")
    ax.set_title("Human vs LLM Content Evaluation")
    ax.legend()

    fig.tight_layout()

    plt.close(fig)

    return fig


with gr.Blocks(
    title="CommercePulse AI"
) as app:

    gr.Markdown("""
# CommercePulse AI
### Campaign Intelligence & Marketing Operations

An AI-powered campaign review and planning prototype
for e-commerce marketing teams.

**Synthetic data only — independent portfolio project,
not an official Shopee product.**
""")

    with gr.Tab("Campaign Overview"):

        gr.Markdown(campaign_overview())

        gr.Plot(
            value=category_chart(),
            label="Category performance"
        )

        gr.Dataframe(
            value=run_query("q02_category"),
            interactive=False,
            label="Category metrics"
        )

        query = gr.Dropdown(
            choices=[
                p.stem
                for p in sorted(
                    (ROOT / "sql").glob("*.sql")
                )
            ],
            value="q01_funnel",
            label="Explore SQL evidence"
        )

        sql_button = gr.Button("View SQL results")

        sql_output = gr.Dataframe(
            interactive=False
        )

        sql_button.click(
            fn=run_query,
            inputs=query,
            outputs=sql_output
        )

    with gr.Tab("AI Insights"):

        with gr.Row():

            version = gr.Radio(
                choices=["v1", "v2"],
                value="v1",
                label="Live prompt version",
                interactive=False
            )

            mode = gr.Radio(
                choices=[SAVED_MODE, LIVE_MODE],
                value=SAVED_MODE,
                label="Execution mode"
            )

        run_button = gr.Button(
            "Run Campaign Review",
            variant="primary"
        )

        status_output = gr.Markdown()

        insight_output = gr.Dataframe(
            interactive=False,
            label="Claim verification results"
        )

        with gr.Accordion(
            "Detailed SQL verification",
            open=False
        ):

            checked_output = gr.JSON()

    with gr.Tab("Campaign Planner"):

        gr.Markdown("""
## Next-campaign recommendations

Category-level plans and example creative templates
for participating sellers and creators.

Run the campaign review in the AI Insights tab first.
""")

        brief_output = gr.Markdown()

        hooks_output = gr.Dataframe(
            interactive=False,
            label="Bilingual content hooks"
        )

        with gr.Accordion(
            "Verified supporting evidence",
            open=False
        ):

            evidence_output = gr.JSON()

    with gr.Tab("Evaluation"):

        gr.Markdown("""
## Measured system performance

Three runs per insight prompt and
20 human-scored bilingual content samples.
""")

        gr.Dataframe(
            value=evaluation_table(),
            interactive=False
        )

        gr.Plot(value=quality_chart())

        gr.Markdown("""
### Limitations

- Synthetic data, not actual Shopee campaign logs.
- Numeric and structured grounding checks do not
  guarantee complete natural-language accuracy.
- Decoy claim rate is a query-based proxy.
- One human evaluator and a small content sample.
- Gemini is both the content generator and evaluator.
- Assisted manual timing is not a controlled
  productivity experiment.
- Automated runtime excludes human review and approval.
- Results do not establish real commercial impact.
""")

    mode.change(
        fn=prompt_selector_update,
        inputs=mode,
        outputs=version
    )

    run_button.click(
        fn=run_pipeline,
        inputs=[version, mode],
        outputs=[
            status_output,
            insight_output,
            checked_output,
            brief_output,
            hooks_output,
            evidence_output
        ],
        concurrency_limit=1
    )


if __name__ == "__main__":

    app.launch(
        server_name="127.0.0.1",
        share=False,
        inbrowser=True
    )
