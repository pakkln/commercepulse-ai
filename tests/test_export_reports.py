import json

import pytest

import export_reports


def summary(recall):
    return {
        version: {"mean_metrics": {
            "insight_recall": recall,
            "false_insight_rate": 0.0,
            "numeric_accuracy": 1.0,
            "grounding_rate": 1.0,
            "total_runtime_sec": 2.0,
            "total_tokens": 100
        }}
        for version in ("v1", "v2")
    }


def test_prompt_comparison_labels_and_values():
    lines = export_reports.prompt_comparison(summary(0.8), summary(1.0))
    assert lines[0] == "| Metric | Original v1 | Original v2 | Corrected v1 | Corrected v2 |"
    assert "| M1 — Verified pattern recall | 80.00% | 80.00% | 100.00% | 100.00% |" in lines
    assert "| Mean runtime | 2.000 s | 2.000 s | 2.000 s | 2.000 s |" in lines
    assert "| Mean tokens | 100 | 100 | 100 | 100 |" in lines


def test_export_metrics_preserves_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(export_reports, "RESULTS", tmp_path)
    inputs = {
        "evaluation/summary.json": summary(0.8),
        "evaluation_rescored/summary.json": summary(1.0),
        "content_evaluation/summary.json": {
            "human_quality_score": 4.0, "human_llm_agreement": 0.9
        },
        "content_evaluation_v2/summary.json": {
            "human_criterion_means": {"natural_thai": 3.0},
            "judge_criterion_means": {"natural_thai": 5.0},
            "criterion_agreement": {"natural_thai": {
                "exact_match_rate": 0.0, "within_one_point_rate": 0.0,
                "mean_signed_difference": 2.0, "pearson_correlation": None,
                "correlation_note": "undefined: judge gave constant scores"
            }}
        },
        "efficiency/summary.json": {
            "pipeline_runtime_sec": 2.0, "manual_runtime_sec": 10.0,
            "time_reduction_percent": 80.0, "total_tokens": 100
        }
    }
    for name, data in inputs.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(data))
    before = {name: (tmp_path / name).read_bytes() for name in inputs}
    export_reports.export_metrics()
    output = (tmp_path / "eval_table.md").read_text()
    assert "80.00% | 80.00% | 100.00% | 100.00%" in output
    assert "Human-LLM agreement (original average-score rule) | 90.00%" in output
    assert "| natural_thai | 3.00 | 5.00 | 0.00% | 0.00% | +2.00 | undefined: judge gave constant scores |" in output
    assert "Observed time reduction (illustrative, single run per workflow, excludes automated review) | 80.00%" in output
    assert before == {name: (tmp_path / name).read_bytes() for name in inputs}


def test_missing_rescored_summary_does_not_overwrite_report(tmp_path, monkeypatch):
    monkeypatch.setattr(export_reports, "RESULTS", tmp_path)
    original = tmp_path / "evaluation" / "summary.json"
    original.parent.mkdir()
    original.write_text(json.dumps(summary(0.8)))
    report = tmp_path / "eval_table.md"
    report.write_text("existing report")
    with pytest.raises(FileNotFoundError, match="evaluation_rescored"):
        export_reports.export_metrics()
    assert report.read_text() == "existing report"


def test_dashboard_recall_labels():
    assert export_reports.dashboard_recall_rows(summary(0.8), summary(1.0)) == [
        {"Metric": "M1 — Verified pattern recall (original scoring rule)", "Result": "v1: 80.00% / v2: 80.00%"},
        {"Metric": "M1 — Verified pattern recall (corrected scoring rule)", "Result": "v1: 100.00% / v2: 100.00%"}
    ]
