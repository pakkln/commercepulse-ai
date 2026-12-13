# Evaluation Results

Original scoring rule vs corrected scoring rule (same saved model outputs).

| Metric | Original v1 | Original v2 | Corrected v1 | Corrected v2 |
|---|---:|---:|---:|---:|
| M1 — Verified pattern recall | 93.33% | 86.67% | 100.00% | 100.00% |
| M2 — Decoy claim rate | 0.00% | 0.00% | 0.00% | 0.00% |
| M3 — Numeric accuracy | 100.00% | 100.00% | 100.00% | 100.00% |
| M4 — Structured grounding | 100.00% | 100.00% | 100.00% | 100.00% |
| Mean runtime | 2.721 s | 3.173 s | 2.774 s | 3.141 s |
| Mean tokens | 4784 | 5037 | 4784 | 5037 |

The original rule rejected valid free_shipping versus fixed_off comparisons. The corrected rule accepts a different baseline for the planted segment when the direction and structured evidence match.
Re-scoring re-runs the SQL checker, so checker runtime can differ; model-generation timings and token counts are reused.

| Content and efficiency metrics | Result |
|---|---:|
| M5 — Human quality | 4.30/5 |
| M6 — Human-LLM agreement (original average-score rule) | 95.00% |
| Automated runtime | 12.283 s |
| Assisted manual runtime | 1530.691 s |
| Observed time reduction (illustrative, single run per workflow, excludes automated review) | 99.20% |
| Tokens per benchmark run | 9,352 |
| API cost | 0 — Gemini free-tier usage |

## M6 — Per-criterion agreement (same saved scores)

| Criterion | Human mean | Judge mean | Exact match | Within one point | Judge minus human | Pearson r |
|---|---:|---:|---:|---:|---:|---|
| factual | 4.65 | 4.70 | 60.00% | 95.00% | +0.05 | 0.147 |
| alignment | 4.10 | 4.55 | 40.00% | 95.00% | +0.45 | 0.558 |
| natural_thai | 3.85 | 5.00 | 25.00% | 60.00% | +1.15 | undefined: judge gave constant scores |
| actionability | 4.60 | 4.65 | 70.00% | 95.00% | +0.05 | 0.541 |

Positive signed differences indicate judge leniency; constant scores make correlation undefined.

## Methodology

- Three runs per insight prompt.
- Twenty bilingual hook samples with one human evaluator.
- Agreement means average scores within one point.
- Decoy claim rate is a query-based proxy.
- Efficiency compares one assisted manual report with one automated run.
- Automated runtime excludes human review.
- All data is synthetic.