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
| M6 — Human-LLM agreement | 95.00% |
| Automated runtime | 12.283 s |
| Assisted manual runtime | 1530.691 s |
| Observed time reduction | 99.20% |
| Tokens per benchmark run | 9,352 |
| API cost | 0 — Gemini free-tier usage |

## Methodology

- Three runs per insight prompt.
- Twenty bilingual hook samples with one human evaluator.
- Agreement means average scores within one point.
- Decoy claim rate is a query-based proxy.
- Efficiency compares one assisted manual report with one automated run.
- Automated runtime excludes human review.
- All data is synthetic.