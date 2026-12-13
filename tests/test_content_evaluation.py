import shutil
from pathlib import Path

import pytest

import evaluate_content as ec


@pytest.mark.parametrize("human,judge,exact,within,bias,corr", [
    ([1, 2, 3], [1, 2, 3], 1, 1, 0, 1),
    ([1, 2, 3], [3, 2, 1], 1/3, 1/3, 0, -1),
    ([3, 4, 5], [5, 5, 5], 1/3, 2/3, 1, None),
    ([5, 5, 5], [3, 4, 5], 1/3, 2/3, -1, None),
    ([5, 5, 5], [5, 5, 5], 1, 1, 0, None)
])
def test_criterion_agreement(human, judge, exact, within, bias, corr):
    result = ec.criterion_agreement(human, judge)
    assert result["exact_match_rate"] == pytest.approx(exact)
    assert result["within_one_point_rate"] == pytest.approx(within)
    assert result["mean_signed_difference"] == pytest.approx(bias)
    if corr is None:
        assert result["pearson_correlation"] is None
        assert "constant scores" in result["correlation_note"]
    else:
        assert result["pearson_correlation"] == pytest.approx(corr)
        assert result["correlation_note"] is None


@pytest.fixture
def saved_scores(tmp_path, monkeypatch):
    source = Path(ec.__file__).resolve().parents[1] / "results/content_evaluation"
    original = tmp_path / "results/content_evaluation"
    shutil.copytree(source, original)
    monkeypatch.setattr(ec, "ROOT", tmp_path)
    monkeypatch.setattr(ec, "OUT", original)
    monkeypatch.setattr(ec, "RESCORED_OUT", tmp_path / "results/content_evaluation_v2")
    return original


def test_saved_scores_rescore(saved_scores):
    before = {p.name: p.read_bytes() for p in saved_scores.iterdir() if p.is_file()}
    result = ec.summarize()
    thai = result["criterion_agreement"]["natural_thai"]
    assert result["human_llm_agreement"] == 0.95
    assert thai["exact_match_rate"] == 0.25
    assert thai["within_one_point_rate"] == 0.60
    assert thai["mean_signed_difference"] == 1.15
    assert thai["pearson_correlation"] is None
    assert thai["correlation_note"] == "undefined: judge gave constant scores"
    assert ec.load_json(ec.RESCORED_OUT / "summary.json") == result
    assert before == {p.name: p.read_bytes() for p in saved_scores.iterdir() if p.is_file()}


@pytest.mark.parametrize("filename", ["samples.json", "human_scores.csv", "judge_scores.json"])
def test_missing_saved_scores(saved_scores, filename):
    (saved_scores / filename).unlink()
    with pytest.raises(FileNotFoundError):
        ec.summarize()
    assert not ec.RESCORED_OUT.exists()


def test_duplicate_sample_ids(saved_scores):
    path = saved_scores / "samples.json"
    samples = ec.load_json(path)
    samples[1]["sample_id"] = samples[0]["sample_id"]
    ec.save_json(path, samples)
    with pytest.raises(ValueError, match="Exactly 20"):
        ec.summarize()
    assert not ec.RESCORED_OUT.exists()


def test_output_redirect_rejected(saved_scores):
    ec.RESCORED_OUT.symlink_to(saved_scores, target_is_directory=True)
    before = (saved_scores / "summary.json").read_bytes()
    with pytest.raises(ValueError, match="redirected"):
        ec.summarize()
    assert (saved_scores / "summary.json").read_bytes() == before


def test_summary_redirect_rejected(saved_scores):
    ec.RESCORED_OUT.mkdir()
    (ec.RESCORED_OUT / "summary.json").symlink_to(saved_scores / "summary.json")
    before = (saved_scores / "summary.json").read_bytes()
    with pytest.raises(ValueError, match="redirected"):
        ec.summarize()
    assert (saved_scores / "summary.json").read_bytes() == before
