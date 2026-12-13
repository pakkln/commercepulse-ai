import json
import sys
from types import SimpleNamespace

import pytest

import evaluate


@pytest.fixture
def p3():
    return next(
        pattern for pattern in evaluate.load_answer_key()["patterns"]
        if pattern["id"] == "P3"
    )


@pytest.fixture
def claim():
    return {
        "query_id": "q05_voucher",
        "category": "FMCG",
        "metric": "CVR",
        "segment_a": "free_shipping",
        "segment_b": "pct_off",
        "lift": 0.3
    }


@pytest.mark.parametrize("changes,expected", [
    ({}, True),
    ({"segment_b": "fixed_off"}, True),
    ({"segment_a": "pct_off", "segment_b": "free_shipping", "lift": -0.2}, True),
    ({"segment_a": "fixed_off", "segment_b": "free_shipping", "lift": -0.2}, True),
    ({"lift": -0.3}, False),
    ({"lift": 0}, False),
    ({"segment_a": "fixed_off", "segment_b": "free_shipping", "lift": 0.2}, False),
    ({"segment_a": "fixed_off", "segment_b": "pct_off"}, False),
    ({"segment_b": "free_shipping"}, False),
    ({"category": "Fashion"}, False),
    ({"metric": "CTR"}, False),
    ({"query_id": "q03_fashion_style"}, False)
])
def test_matches_pattern(p3, claim, changes, expected):
    assert evaluate.matches_pattern({**claim, **changes}, p3) is expected


def test_recall_requires_verified_claims(p3, claim):
    report = {"checked_claims": [{"claim": claim, "verified": False}]}
    assert evaluate.calculate_recall(report, {"patterns": [p3]})["patterns_found"] == []
    report["checked_claims"][0]["verified"] = True
    report["checked_claims"].append(report["checked_claims"][0])
    assert evaluate.calculate_recall(report, {"patterns": [p3]})["patterns_found"] == ["P3"]


@pytest.fixture
def saved_inputs(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    for version in ("v1", "v2"):
        for index in range(1, evaluate.RUNS + 1):
            path = source / f"{version}_run_{index}.json"
            path.write_text(json.dumps({"report": {"prompt_version": version}}))
    (source / "summary.json").write_text("original summary")
    return source


@pytest.fixture
def forbid_api(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Gemini must not be called")

    monkeypatch.setitem(sys.modules, "insights", SimpleNamespace(generate_insights=fail))


def fake_evaluate(report):
    return {
        "prompt_version": report["prompt_version"],
        "insight_recall": 1.0,
        "false_insight_rate": 0.0,
        "numeric_accuracy": 1.0,
        "grounding_rate": 1.0,
        "verification_rate": 1.0,
        "total_runtime_sec": 1.0,
        "total_tokens": 10
    }


def snapshot(directory):
    return {path.name: path.read_bytes() for path in directory.iterdir()}


def test_rescore_preserves_inputs(saved_inputs, tmp_path, monkeypatch, forbid_api):
    monkeypatch.setattr(evaluate, "evaluate_report", fake_evaluate)
    original = snapshot(saved_inputs)
    destination = tmp_path / "output"
    summary = evaluate.run_evaluation(saved_inputs, destination)
    assert snapshot(saved_inputs) == original
    assert set(snapshot(destination)) == set(original)
    assert json.loads((destination / "summary.json").read_text()) == summary
    for name in original.keys() - {"summary.json"}:
        assert json.loads((destination / name).read_text())["report"] == json.loads(original[name])["report"]


def test_missing_report_fails_before_writing(saved_inputs, tmp_path, monkeypatch, forbid_api):
    (saved_inputs / "v2_run_3.json").unlink()
    destination = tmp_path / "output"
    monkeypatch.setattr(evaluate, "evaluate_report", lambda report: pytest.fail("Unexpected evaluation"))
    original = snapshot(saved_inputs)
    with pytest.raises(FileNotFoundError, match="v2_run_3.json"):
        evaluate.run_evaluation(saved_inputs, destination)
    assert not destination.exists()
    assert snapshot(saved_inputs) == original


@pytest.mark.parametrize("relative", [".", "child", ".."])
def test_input_output_must_be_separate(saved_inputs, relative):
    with pytest.raises(ValueError, match="separate"):
        evaluate.run_evaluation(saved_inputs, saved_inputs / relative)


@pytest.mark.parametrize("protected", evaluate.PROTECTED_DIRS)
def test_protected_output_rejected(saved_inputs, protected):
    with pytest.raises(ValueError, match="protected"):
        evaluate.run_evaluation(saved_inputs, protected)


def test_generation_cannot_write_to_rescored_dir(saved_inputs):
    with pytest.raises(ValueError, match="separate output directory from re-scoring"):
        evaluate.run_evaluation(saved_inputs, evaluate.RESCORED_DIR, generate_missing=True)


def test_generation_requires_explicit_opt_in(saved_inputs, tmp_path, monkeypatch):
    (saved_inputs / "v2_run_3.json").unlink()
    calls = []

    def generate(version):
        calls.append(version)
        return {"prompt_version": version}

    monkeypatch.setitem(sys.modules, "insights", SimpleNamespace(generate_insights=generate))
    monkeypatch.setattr(evaluate, "evaluate_report", fake_evaluate)
    original = snapshot(saved_inputs)
    evaluate.run_evaluation(saved_inputs, tmp_path / "output", generate_missing=True)
    assert calls == ["v2"]
    assert snapshot(saved_inputs) == original


def test_saved_run_recall(database, tmp_path, forbid_api):
    original = snapshot(evaluate.ORIGINAL_DIR)
    destination = tmp_path / "rescored"
    summary = evaluate.run_evaluation(evaluate.ORIGINAL_DIR, destination)
    expected = sorted(evaluate.PATTERN_QUERIES)
    for version in ("v1", "v2"):
        runs = summary[version]["individual_runs"]
        found = [run["patterns_found"] for run in runs]
        assert found == [expected] * evaluate.RUNS, found
        assert summary[version]["mean_metrics"]["insight_recall"] == 1.0
    assert snapshot(evaluate.ORIGINAL_DIR) == original
