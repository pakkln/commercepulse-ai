# CommercePulse AI

AI-powered campaign intelligence and marketing automation for e-commerce teams.

CommercePulse AI transforms campaign performance data into SQL-verified marketing insights, bilingual campaign briefs, and short-video and livestream content guidelines.

## Key Features

- **Campaign Analytics:** Nine SQL queries covering revenue, conversion, content performance, and voucher effectiveness.
- **AI & Claim Verification:** Gemini-generated insights validated against SQL evidence using a deterministic claim checker.
- **Campaign Planning:** Data-grounded Thai/English campaign briefs and creative guidelines.
- **Interactive Dashboard:** Gradio interface with live generation, saved results, and evaluation metrics.

## Architecture

```mermaid
flowchart TD
    A[Synthetic Campaign Data] --> B[DuckDB SQL]
    B --> C[Gemini]
    C --> D[SQL Claim Checker]
    B --> D
    D --> E[Verified Insights]
    D --> F[Flagged Claims]
    E --> G[Bilingual Campaign Briefs and Hooks]
    G --> H[Gradio Dashboard]
    D --> I[Evaluation]
    G --> I
```

## Evaluation Results

| Metric | Original v1 | Original v2 | Corrected v1 | Corrected v2 |
|---|---:|---:|---:|---:|
| Verified pattern recall | 93.33% | 86.67% | 100% | 100% |
| Decoy claim rate | 0% | 0% | 0% | 0% |
| Numeric accuracy | 100% | 100% | 100% | 100% |
| Structured grounding | 100% | 100% | 100% | 100% |

Original and corrected scoring rules use the same saved model outputs. The original rule incorrectly excluded valid free-shipping comparisons against fixed discounts. Both prompts have equal corrected recall; v1 remains the default because it used fewer tokens and less observed runtime. See the [generated comparison](results/eval_table.md) for timings and scoring details.

| Additional Evaluation | Result |
|---|---:|
| Claim checker tests | 8/8 passed |
| Human content quality | 4.30/5 |
| Human–LLM agreement (original average-score rule) | 95% |
| Natural Thai (per criterion) | 25% exact; 60% within one point; judge constant at 5/5 |
| Automated pipeline runtime | 12.283 s |

Evaluated across six insight-generation runs and 20 bilingual content samples. The original 95% agreement is not objective accuracy; natural Thai correlation is undefined because the judge gave constant scores. See the [per-criterion results](results/eval_table.md).

## Dataset & Tech Stack

3,220 synthetic records across four relational tables, containing five planted performance patterns and two decoy variables.

Category allocation is informed by [Thailand's Ministry of Commerce data](https://www.moc.go.th/th/gallery/category/detail/id/5/iid/1635) for DBD-supported Shopee sellers.

**Python · SQL · DuckDB · Gemini API · Pydantic · pandas · NumPy · Gradio**

## Quick Start

```bash
git clone https://github.com/pakkln/commercepulse-ai.git
cd commercepulse-ai

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python data/generate_data.py
python app.py
```

Use saved benchmark mode for offline demonstrations. Live generation requires a Gemini API key configured in `.env`.

## Documentation & Outputs

- [Technical documentation](docs/PROJECT_DETAILS.md)
- [Campaign performance report](results/sample_report.md)
- [Bilingual campaign brief](results/sample_brief.md)
- [Detailed evaluation results](results/eval_table.md)

## Limitations

This independent prototype uses synthetic data and limited evaluation samples. Verification covers structured claims, not complete natural-language meaning. Results do not establish real-world commercial impact.


## Dashboard

![CommercePulse AI Dashboard](docs/images/overview.png)

[AI Insights](docs/images/insights.png) ·
[Campaign Planner](docs/images/planner.png) ·
[Evaluation](docs/images/evaluation.png)
