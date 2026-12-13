# CommercePulse AI — Technical Documentation

## 1. Project Overview

CommercePulse AI is an end-to-end marketing automation prototype that reviews e-commerce campaign performance, generates evidence-grounded insights, validates numerical claims, and translates verified findings into next-campaign marketing briefs.

### Business Problem

Marketing and Campaign Operations teams need to analyze campaign performance across product categories, content formats, posting schedules, and promotional incentives.

Although large language models can accelerate report preparation, their outputs may contain inaccurate numbers, unsupported conclusions, or recommendations that do not align with available evidence.

CommercePulse AI addresses these challenges by combining deterministic SQL analytics with structured AI generation and automated claim verification.

### Target Users

The system is designed for platform-level marketing teams responsible for campaign coordination, performance analysis, content planning, and promotional strategy.

Product-specific content hooks serve as example creative guidelines for participating sellers and creators.

## 2. System Architecture

```mermaid
flowchart TD
    A[Python Data Generator] --> B[(DuckDB)]
    B --> C[Nine SQL Queries]
    C --> D[Structured Evidence]
    D --> E[Gemini Insight Generator]
    F[Prompt v1 or v2] --> E
    E --> G[SQL Claim Checker]
    B --> G
    G --> H[Verified Structured Insights]
    G --> I[Flagged Claims]
    H --> J[Campaign Brief Generator]
    K[Product and Voucher Catalog] --> J
    J --> L[Bilingual Campaign Briefs]
    J --> M[Content Hooks]
    L --> N[Structural Validation]
    M --> N
    G --> O[Evaluation]
    N --> O
    P[Planted Answer Key] --> O
    O --> Q[Gradio Dashboard]
    N --> Q
```

The workflow separates deterministic data processing from probabilistic language generation.

SQL performs numerical calculations, Gemini interprets the results, and the claim checker validates structured outputs before they are used for campaign planning.

The planted answer key is reserved for evaluation and is not supplied to the LLM.

## 3. Dataset Design

### 3.1 Market Context

The synthetic dataset's category allocation is informed by 2025 Shopee sales shares reported for sellers supported by Thailand's Department of Business Development (DBD).

| Category | Reported sales share | Synthetic allocation |
|---|---:|---:|
| FMCG | 44.56% | 45% |
| Fashion | 27.14% | 27% |
| Lifestyle | 26.56% | 27% |
| Electronics | 1.31% | 1% |

Source: [Thailand Ministry of Commerce, 19 February 2026](https://www.moc.go.th/th/gallery/category/detail/id/5/iid/1635).

FMCG and Fashion were selected as the focus categories for campaign brief generation because they represent approximately 72% of the reported sales distribution.

These figures cover DBD-supported sellers, not the entire Shopee Thailand marketplace. Sales share does not represent profit share.

### 3.2 Database Schema

The synthetic dataset contains 3,220 records across four relational tables.

| Table | Records | Purpose |
|---|---:|---|
| products | 200 | Product catalog and stock |
| vouchers | 20 | Promotional voucher information |
| content | 1,500 | Content characteristics |
| performance | 1,500 | Campaign performance measurements |

```mermaid
erDiagram
    PRODUCTS ||--o{ CONTENT : featured_in
    VOUCHERS ||--o{ CONTENT : associated_with
    CONTENT ||--|| PERFORMANCE : measured_by

    PRODUCTS {
        string product_id PK
        string name
        string category
        float price
        int stock
    }

    VOUCHERS {
        string voucher_id PK
        string type
        float value
        string category_scope
    }

    CONTENT {
        string content_id PK
        string product_id FK
        string voucher_id FK
        string format
        string style
        int duration_sec
        int post_hour
        string weekday
        string thumbnail_tone
    }

    PERFORMANCE {
        string content_id PK
        int views
        int clicks
        int add_to_cart
        int orders
        int voucher_redemptions
        float revenue
    }
```

### 3.3 Planted Patterns

Synthetic data provides a controlled environment in which the expected relationships are known before AI evaluation.

Five performance patterns were introduced alongside random variation.

| ID | Category | Expected relationship |
|---|---|---|
| P1 | Fashion | Styling content CVR approximately 1.4 times Showcase CVR |
| P2 | FMCG | Livestreams posted during hours 20–22 achieve approximately 1.5 times average orders |
| P3 | FMCG | Free shipping voucher CVR approximately 1.3 times percentage-discount CVR |
| P4 | Lifestyle | Review content CTR approximately 1.3 times other styles |
| P5 | All | Short videos lasting 30 seconds or less achieve approximately 1.25 times longer-video CTR |

Two decoy variables were included without deliberately planted performance effects:

- D1: Weekday of posting.
- D2: Warm versus cool thumbnail tone.

Random variation may still produce descriptive differences between decoy groups.

The dataset is reproducible using a fixed random seed. Expected patterns are stored in `data/answer_key.json`.

## 4. SQL Analytics

DuckDB was selected as an embedded analytical database because it supports SQL-based aggregation without requiring a separate database server.

### 4.1 Query Registry

Each SQL query has a unique identifier corresponding to its filename.

| Query ID | Analytical purpose |
|---|---|
| q01_funnel | Overall campaign funnel |
| q02_category | Category-level performance |
| q03_fashion_style | Fashion content style comparison |
| q04_livestream_slot | FMCG livestream timing |
| q05_voucher | FMCG voucher effectiveness |
| q06_lifestyle_style | Lifestyle content style |
| q07_video_duration | Short-video duration comparison |
| q08_weekday | Weekday performance |
| q09_thumbnail | Thumbnail tone comparison |

### 4.2 Metric Definitions

**Click-through rate (CTR)**

```text
CTR = Total clicks / Total views
```

**Add-to-cart rate**

```text
Add-to-cart rate = Total add-to-cart events / Total clicks
```

**Conversion rate (CVR)**

```text
CVR = Total orders / Total clicks
```

**Average order value (AOV)**

```text
AOV = Total revenue / Total orders
```

**Relative lift**

```text
Relative lift = (Value A - Value B) / Value B
```

Revenue represents synthetic gross revenue before promotional deductions.

Aggregated rates are calculated using summed numerator and denominator values rather than unweighted averages of individual rates.

### 4.3 Measured Campaign Performance

| Metric | Result |
|---|---:|
| Views | 5,659,617 |
| Clicks | 397,359 |
| Add-to-cart events | 126,593 |
| Orders | 34,210 |
| Gross revenue | THB 6,194,531 |
| CTR | 7.02% |
| Add-to-cart rate | 31.86% |
| CVR | 8.61% |
| AOV | THB 181.07 |

### 4.4 Measured Planted Relationships

| Pattern | Segment A | Segment B | Observed ratio |
|---|---:|---:|---:|
| P1 — Fashion styling CVR | 11.35% | 7.79% | 1.46x |
| P2 — FMCG evening livestream orders | 43.44 | 27.03 | 1.61x |
| P3 — FMCG free shipping CVR | 10.37% | 8.13% | 1.28x |
| P4 — Lifestyle review CTR | 9.37% | 6.94% | 1.35x |
| P5 — Short-video CTR | 8.29% | 6.60% | 1.26x |

These are observed descriptive relationships in the generated dataset, not estimates of causal effects.

## 5. AI Insight Generation

### 5.1 Model Configuration

| Configuration | Value |
|---|---|
| Model | gemini-3.1-flash-lite |
| Insight temperature | 0.2 |
| Brief temperature | 0.5 |
| Judge temperature | 0.1 |
| Output format | Structured JSON |
| Schema validation | Pydantic |

The insight generation model receives aggregated SQL results and query metadata rather than raw campaign records.

### 5.2 Structured Output

Each generated insight follows a predefined schema.

```json
{
  "claim": "Description of an observed relationship",
  "category": "Fashion",
  "metric": "CVR",
  "segment_a": "styling",
  "segment_b": "showcase",
  "value_a": 0.1135,
  "value_b": 0.0779,
  "lift": 0.457,
  "query_id": "q03_fashion_style"
}
```

Structured outputs enable deterministic verification of individual fields and reduce ambiguity during downstream processing.

Pydantic validates the structure and data types of the response. It does not independently establish factual accuracy.

### 5.3 Prompt Engineering

Two prompt configurations were evaluated.

| Prompt | Design |
|---|---|
| v1 | Concise baseline instructions for evidence-based analysis |
| v2 | More detailed analytical constraints and guidance for supported comparisons |

Both versions received the same SQL evidence, query registry, output schema, model configuration, and shared rules.

Three runs were conducted for each version.

This experiment examines whether additional prompt instructions improve the discovery of relevant performance relationships without introducing unsupported claims.

## 6. SQL Claim Checker

### 6.1 Purpose

The claim checker reduces reliance on the LLM's numerical reasoning by independently validating generated structured claims.

Rather than asking another LLM whether an insight is correct, the system retrieves the original SQL results and compares the generated values against them.

### 6.2 Verification Process

```mermaid
flowchart TD
    A[Generated Insight] --> B{Valid Query ID?}
    B -->|No| H[Flag Claim]
    B -->|Yes| C{Supported Metric and Segments?}
    C -->|No| H
    C -->|Yes| D[Retrieve SQL Evidence]
    D --> E{Category Scope Valid?}
    E -->|No| H
    E -->|Yes| F{Numbers and Lift Within Tolerance?}
    F -->|No| H
    F -->|Yes| G[Verified Claim]
```

The checker validates:

- Query identifier existence.
- Metric compatibility with the referenced query.
- Existence of both comparison segments.
- Distinct and unambiguous segment selection.
- Category scope.
- Numerical values.
- Relative lift.

SQL results can be cached within a report verification run to avoid unnecessary repeated queries.

### 6.3 Numerical Tolerance

Generated numerical values must fall within 1% relative error of the SQL-derived values.

```text
Absolute difference = |Generated value - SQL value|

Allowed error = |SQL value| × 0.01
```

For example, a SQL conversion rate of 0.10 permits a generated value between 0.099 and 0.101.

Both comparison values and relative lift must pass validation.

### 6.4 Verification Outcomes

Numeric accuracy and structured grounding are measured separately.

A claim is marked as verified only when both checks pass.

Potentially unsupported causal or statistical language can also be flagged through text-based warnings. These warnings are supplementary and are not a comprehensive semantic verification mechanism.

Only verified structured evidence is supplied to the campaign brief generator.

### 6.5 Software Tests

| Test case | Expected behavior | Result |
|---|---|---|
| Valid claim | Accept | Pass |
| Incorrect numerical value | Flag | Pass |
| Incorrect category scope | Flag | Pass |
| Invalid query ID | Flag | Pass |
| Nonexistent segment | Flag | Pass |
| Incorrect relative lift | Flag | Pass |
| Unsupported metric | Flag | Pass |
| Duplicate comparison segment | Flag | Pass |

All eight deterministic checker tests passed. They are parametrized in `tests/test_checker.py`; additional regression tests cover evaluation, report export, API error handling, CLI behavior and dashboard presentation. Run `pytest -q` from the repository root after installing `requirements-dev.txt`. The GitHub Actions workflow is configured to run the suite with synthetic data and no API secrets.

## 7. Campaign Brief and Content Generation

### 7.1 Grounded Campaign Planning

The campaign brief generator receives:

- Verified structured insights.
- Product information.
- Available voucher information.
- Marketing instructions and output requirements.

Original free-text claims are excluded from the downstream evidence payload to reduce propagation of unsupported language.

The product catalog is restricted to selected in-stock products in the FMCG and Fashion categories. Product selection uses stock availability as a simple heuristic, not predicted sales potential.

### 7.2 Generated Deliverables

Each pipeline run produces:

- One FMCG campaign brief.
- One Fashion campaign brief.
- Three FMCG content hooks.
- Three Fashion content hooks.

Outputs include Thai and English versions and cover both short-video and livestream formats.

Each campaign brief contains an objective, audience hypothesis, content strategy, posting schedule, voucher strategy, execution plan, KPIs, and supporting insight references.

Content hooks contain product IDs, voucher IDs, evidence references, content formats, opening hooks, and calls to action.

### 7.3 Structural Validation

The campaign output validator checks required deliverable counts, category compatibility, evidence references, product and voucher references, bilingual content completeness, and format coverage.

Structural validation does not guarantee that every promotional statement is semantically correct.

All generated recommendations require human review before execution.

### 7.4 Marketing Interpretation

Verified insights support campaign experiments such as:

| Category | SQL finding | Proposed campaign experiment |
|---|---|---|
| FMCG | Higher evening livestream orders | Test additional evening livestream placements |
| FMCG | Higher free shipping CVR | Evaluate free shipping incentives |
| Fashion | Higher styling-content CVR | Promote mix-and-match and outfit demonstrations |
| All | Higher CTR for shorter videos | Test short-video creative guidelines |

Audience targeting and specific creative concepts remain marketing hypotheses unless supported by additional audience-level evidence.

## 8. Evaluation Methodology and Results

Seven evaluation metrics were implemented to assess insight discovery, grounding, content quality, and workflow efficiency.

### 8.1 M1 — Verified Pattern Recall

Measures the proportion of planted patterns successfully identified through verified claims.

```text
M1 = Unique verified planted patterns / 5
```

A pattern must match the expected query, category, metric, comparison segments, and direction.

Repeated claims about the same pattern are not counted multiple times.

### 8.2 M2 — Decoy Claim Rate

Measures the proportion of generated claims referencing the weekday or thumbnail decoy queries.

```text
M2 = Decoy-query claims / Total generated claims
```

This implementation is a proxy for unsupported insight discovery. It can penalize legitimate descriptive comparisons and does not detect every type of hallucination.

### 8.3 M3 — Numeric Accuracy

Measures the proportion of claims whose comparison values and relative lift match SQL evidence within the specified tolerance.

```text
M3 = Numerically correct claims / Total claims
```

### 8.4 M4 — Structured Grounding

Measures the proportion of claims with valid structured references, supported metrics, comparison segments, and category scope.

```text
M4 = Structurally grounded claims / Total claims
```

Structured grounding does not establish full natural-language entailment.

### 8.5 Prompt Comparison Results

| Metric | Original v1 | Original v2 | Corrected v1 | Corrected v2 |
|---|---:|---:|---:|---:|
| Verified pattern recall | 93.33% | 86.67% | 100% | 100% |
| Decoy claim rate | 0% | 0% | 0% | 0% |
| Numeric accuracy | 100% | 100% | 100% | 100% |
| Structured grounding | 100% | 100% | 100% | 100% |

Original and corrected scoring rules use the same saved model outputs. The original rule incorrectly excluded valid free-shipping comparisons against fixed discounts. Both prompts have equal corrected recall; v1 remains the default because it used fewer tokens and less observed runtime. See the [generated comparison](../results/eval_table.md) for timings and scoring details.

Individual pattern recall results, original scoring rule versus corrected scoring rule:

| Run | Original v1 | Original v2 | Corrected v1 | Corrected v2 |
|---|---:|---:|---:|---:|
| 1 | 4/5 | 4/5 | 5/5 | 5/5 |
| 2 | 5/5 | 5/5 | 5/5 | 5/5 |
| 3 | 5/5 | 4/5 | 5/5 | 5/5 |

The original scoring rule counted 14/15 and 13/15 pattern opportunities for v1 and v2 respectively. Under corrected scoring, both achieved 15/15. The FMCG voucher claims were present and verified; the scoring rule incorrectly rejected their baseline. No new model outputs were generated.

The original evaluation is preserved in `results/evaluation/`; corrected results are in `results/evaluation_rescored/`. Model-generation timings and token counts are reused, while checker runtime is measured again. The small number of runs does not establish general superiority or statistical significance.

### 8.6 M5 — Human Content Quality

Twenty bilingual content samples were evaluated, comprising ten FMCG and ten Fashion examples.

The samples were generated from a selected successful insight report.

Each sample was scored from one to five using four criteria.

| Criterion | Assessment focus |
|---|---|
| Factual accuracy | Product and voucher correctness |
| Insight alignment | Consistency with verified evidence |
| Natural Thai | Fluency and suitability for Thai audiences |
| Actionability | Practical usefulness and clarity |

The four criterion scores were averaged per sample and then averaged across all 20 samples.

| Criterion | Human score | LLM score |
|---|---:|---:|
| Factual accuracy | 4.65 | 4.70 |
| Insight alignment | 4.10 | 4.55 |
| Natural Thai | 3.85 | 5.00 |
| Actionability | 4.60 | 4.65 |
| Overall | 4.30 | 4.725 |

The measured human content quality score was 4.30/5.

### 8.7 M6 — Human–LLM Judge Agreement

Gemini independently evaluated the same 20 samples without receiving the human scores.

Agreement was defined as an absolute difference of no more than one point between the human and LLM average sample scores.

```text
M6 = Samples within one point / Total samples
```

| Metric | Result |
|---|---:|
| Samples evaluated | 20 |
| Samples meeting agreement threshold | 19 |
| Human–LLM agreement (original average-score rule) | 95% |
| Mean absolute score difference | 0.50 |
| Mean human score | 4.30 |
| Mean LLM score | 4.725 |

The corrected per-criterion analysis uses the same saved scores, without new API calls. The original aggregate agreement is retained above.

| Criterion | Human mean | Judge mean | Exact match | Within one point | Judge minus human | Pearson r |
|---|---:|---:|---:|---:|---:|---|
| factual | 4.65 | 4.70 | 60.00% | 95.00% | +0.05 | 0.147 |
| alignment | 4.10 | 4.55 | 40.00% | 95.00% | +0.45 | 0.558 |
| natural_thai | 3.85 | 5.00 | 25.00% | 60.00% | +1.15 | undefined: judge gave constant scores |
| actionability | 4.60 | 4.65 | 70.00% | 95.00% | +0.05 | 0.541 |

Positive signed differences indicate judge leniency. Pearson correlation is undefined when either scorer assigns constant scores. These descriptive statistics use one human evaluator and 20 samples.

The results reveal a notable discrepancy in Thai-language evaluation.

Gemini assigned every sample a perfect Natural Thai score, while the human evaluator's mean was 3.85.

This suggests that the automated judge may be insufficiently sensitive to localization quality.

The 95% agreement rate is threshold-based agreement, not objective accuracy. The same model is used for content generation and evaluation, which may introduce self-evaluation bias.

### 8.8 M7 — Workflow Efficiency

The automated pipeline was timed using Python's `time.perf_counter()`.

The timed workflow includes evidence collection, insight generation, claim checking, campaign brief generation, and structural validation.

| Metric | Measured result |
|---|---:|
| Automated pipeline runtime | 12.283 s |
| Insight generation runtime | 2.906 s |
| Brief generation runtime | 9.284 s |
| Verified insights | 5 |
| Campaign briefs | 2 |
| Content hooks | 6 |
| Insight token usage | 4,790 |
| Brief token usage | 4,562 |
| Total token usage | 9,352 |
| Brief structural validation | Passed |

Brief generation accounted for approximately 75.6% of the measured runtime.

An assisted manual report was also timed.

| Comparison metric | Result |
|---|---:|
| Assisted manual workflow | 1,530.691 s |
| Automated workflow | 12.283 s |
| Observed duration difference | 1,518.408 s |
| Arithmetic duration reduction | 99.20% |
| Arithmetic speed ratio | 124.62x |
| API cost | 0 — Gemini free-tier usage |

The assisted manual workflow combines human-written analysis, human-selected marketing strategies and creative concepts, and AI-assisted editing and translation.

The evaluator already knew the dataset and its relationships.

The comparison is illustrative rather than a controlled productivity experiment. Automated runtime excludes human review and approval, and equivalent end-to-end output quality was not independently established.

Therefore, the arithmetic duration reduction should not be interpreted as a demonstrated improvement in commercial productivity.

## 9. Error Analysis

### 9.1 Category Scope Errors

Early development runs generated claims whose numerical values were correct but whose category descriptions did not match the SQL query scope.

This demonstrated that numerical accuracy alone is insufficient for reliable marketing analysis.

Explicit query metadata was added to both prompt configurations, and category validation was incorporated into the deterministic checker.

The final six-run evaluation measured 100% structured grounding for both prompt versions.

### 9.2 Prompt Complexity

Prompt v2 contained more detailed analytical instructions than v1.

However, it achieved lower observed recall in the limited evaluation.

This demonstrates the importance of experimentally comparing prompt configurations instead of assuming that longer prompts automatically produce better results.

### 9.3 Localization Quality

The largest human–LLM scoring discrepancy occurred in Natural Thai.

This suggests that localized marketing language requires evaluation beyond factual correctness and grammatical fluency.

Human review remains important for cultural suitability, natural phrasing, and audience relevance.

### 9.4 API Reliability

A temporary Gemini 503 service-unavailable error occurred during the content evaluation stage.

Completed judge batches were cached locally, allowing evaluation to resume without repeating successful requests.

The Gradio application also includes a saved benchmark mode that allows demonstrations without additional API requests.

## 10. Interactive Dashboard

The Gradio application provides four functional sections.

| Tab | Purpose |
|---|---|
| Campaign Overview | SQL-derived campaign metrics, category charts, and query exploration |
| AI Insights | Insight generation and claim verification |
| Campaign Planner | Bilingual campaign briefs and creative hooks |
| Evaluation | Measured experimental results and limitations |

Two execution modes are available:

**Live generation:** Executes the complete AI workflow using the selected insight prompt.

**Saved benchmark:** Displays previously generated outputs and verifies saved claims against the local database without additional API requests. The live prompt selector is disabled in this mode and enabled for live generation.

The application is designed to run locally.

## 11. Repository Structure

```text
commercepulse-ai/
├── app.py
├── README.md
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
├── .github/
│   └── workflows/tests.yml
├── .env.example
├── .gitignore
├── data/
│   ├── generate_data.py
│   ├── sanity_check.py
│   └── answer_key.json
├── sql/
│   └── Nine analytical SQL queries
├── prompts/
│   ├── insight_v1.md
│   ├── insight_v2.md
│   ├── brief.md
│   └── judge.md
├── src/
│   ├── db.py
│   ├── evidence.py
│   ├── schemas.py
│   ├── insights.py
│   ├── query_registry.py
│   ├── checker.py
│   ├── config.py
│   ├── dashboard_state.py
│   ├── test_api.py
│   ├── catalog.py
│   ├── brief.py
│   ├── evaluate.py
│   ├── evaluate_content.py
│   ├── judge.py
│   ├── benchmark.py
│   └── export_reports.py
├── tests/
│   ├── conftest.py
│   ├── test_checker.py
│   ├── test_evaluate.py
│   ├── test_content_evaluation.py
│   ├── test_export_reports.py
│   ├── test_robustness.py
│   └── test_dashboard_state.py
├── results/
│   ├── development/
│   ├── evaluation/
│   ├── evaluation_rescored/
│   ├── content_evaluation/
│   ├── content_evaluation_v2/
│   ├── efficiency/
│   ├── insights_v1.json / insights_v2.json
│   ├── checked_v1.json / checked_v2.json
│   ├── brief_v2.json
│   ├── manual_catalog.json
│   ├── manual_evidence.json / manual_evidence.txt
│   ├── manual_report.md
│   ├── sample_report.md
│   ├── sample_brief.md
│   └── eval_table.md
└── docs/
    ├── PROJECT_DETAILS.md
    └── images/
```

Generated databases, virtual environments, and API credentials are excluded from version control.

### Result provenance

| Path | Role |
|---|---|
| `results/development/` | Historical prompt-development insight and checker artifacts; not the six-run evaluation. |
| `results/insights_v1.json`, `results/checked_v1.json` | Byte-identical copies of the corresponding v1 development artifacts. |
| `results/insights_v2.json`, `results/checked_v2.json` | Separate saved v2 insight and checker artifacts, different from the v2 development files. |
| `results/brief_v2.json` | Saved v2 brief artifact; not the dashboard's benchmark brief. |
| `results/manual_catalog.json` | Product and voucher reference data for the assisted manual workflow. |
| `results/manual_evidence.json`, `results/manual_evidence.txt` | Saved SQL evidence in JSON and text form for the manual workflow. |
| `results/manual_report.md` | Assisted manual report artifact; not the generated sample report. |
| `results/evaluation/` | Original six model reports and original scoring summary. |
| `results/evaluation_rescored/` | Same model reports re-scored with the corrected pattern rule. |
| `results/content_evaluation/` | Original content samples, human and judge scores, and aggregate summary. |
| `results/content_evaluation_v2/` | Per-criterion analysis of the original scores, without new model calls. |
| `results/efficiency/` | Saved benchmark outputs, raw timings and comparison summary; source for saved dashboard mode. |
| `results/sample_report.md`, `results/sample_brief.md` | Generated exports of the saved benchmark artifacts. |
| `results/eval_table.md` | Generated comparison of original and corrected metrics plus content and efficiency results. |

The top-level historical artifacts are retained for provenance and are not substituted for the benchmark or evaluation inputs. The original result folders should not be overwritten during offline re-scoring. `src/test_api.py` is an explicit live API smoke script, not part of the offline pytest suite.

## 12. Engineering Design Decisions

| Decision | Rationale |
|---|---|
| Synthetic data | Enables reproducible evaluation with known relationships without accessing confidential campaign information |
| DuckDB | Supports local SQL analytics without separate database infrastructure |
| SQL before LLM | Reduces numerical reasoning errors and limits unnecessary data sent to the model |
| Structured JSON | Enables programmatic validation and downstream processing |
| Deterministic claim checker | Independently verifies numerical evidence without relying on another probabilistic model |
| Prompt comparison | Measures the effect of instruction design experimentally |
| Human and LLM evaluation | Examines automated judging while retaining human judgment |
| Cached evaluation outputs | Improves resilience to temporary service errors |
| Saved demonstration mode | Reduces dependence on live API availability |
| Modular Python files | Separates analytics, generation, validation, and evaluation responsibilities |

## 13. Limitations

1. All campaign records are synthetic and do not establish actual commercial impact.
2. Market category shares represent DBD-supported sellers rather than the entire Shopee marketplace.
3. Planted relationships simplify real-world campaign behavior.
4. Descriptive differences do not establish causality or statistical significance.
5. The claim checker verifies structured evidence rather than complete natural-language meaning.
6. Decoy query references are an imperfect proxy for false insights.
7. Prompt comparison uses only three runs per configuration.
8. Content samples originate from a selected successful insight report.
9. Content quality was scored by one human evaluator.
10. The same Gemini model generates and evaluates content; the judge scores samples in batches, which may introduce anchoring.
11. Structural brief validation does not establish complete promotional accuracy.
12. Audience demographics, seller characteristics, and customer behavior are not modeled.
13. The assisted manual benchmark is not an independent productivity experiment.
14. Live generation depends on external API availability and quota limits.

## 14. Future Improvements

### Real Campaign Data

Replace synthetic tables with appropriately authorized and anonymized campaign data.

Extend the schema to include campaign identifiers, seller characteristics, audience segments, advertising expenditure, promotional costs, and historical performance.

### Statistical Analysis

Introduce confidence intervals, minimum sample-size requirements, significance testing, and confounder-aware analysis.

### Semantic Claim Verification

Extend verification beyond numerical and structured fields to detect unsupported causal language, promotional claims, and mismatches between written conclusions and supporting evidence.

### Marketing Experiments

Evaluate recommended strategies through controlled campaign tests using outcomes such as conversion, incremental orders, customer engagement, and promotional cost.

### Content Evaluation

Recruit multiple independent Thai-language evaluators and compare different LLM judges to reduce reliance on self-evaluation.

### Production Integration

Introduce scheduled campaign reporting, monitoring, failure recovery, access controls, and human approval workflows.

## 15. Conclusion

CommercePulse AI demonstrates how SQL analytics, structured LLM outputs, deterministic claim checking, and marketing content generation can be combined into a measurable end-to-end workflow.

The prototype's central contribution is not simply generating marketing content, but establishing a traceable relationship between campaign evidence, generated insights, validation results, and subsequent marketing recommendations.

Its evaluation also demonstrates the importance of measuring AI reliability, comparing prompt configurations, and recognizing the limitations of automated judgment.

This is an independent portfolio project using synthetic data, not an official Shopee product or a demonstration of verified commercial impact.