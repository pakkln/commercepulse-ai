import pytest

from checker import check_claim
from db import run_query


@pytest.fixture(scope="session")
def valid_claim(database):
    df = run_query("q03_fashion_style").set_index("style")
    value_a = float(df.loc["styling", "cvr"])
    value_b = float(df.loc["showcase", "cvr"])

    return {
        "claim": "Fashion styling has a higher CVR than showcase.",
        "category": "Fashion",
        "metric": "CVR",
        "segment_a": "styling",
        "segment_b": "showcase",
        "value_a": value_a,
        "value_b": value_b,
        "lift": (value_a - value_b) / value_b,
        "query_id": "q03_fashion_style"
    }


@pytest.mark.parametrize(
    "changes, expected_numeric, expected_grounding",
    [
        pytest.param({}, True, True, id="valid-claim"),
        pytest.param({"value_a": 2.0}, False, True, id="incorrect-number"),
        pytest.param({"category": "All"}, True, False, id="incorrect-category"),
        pytest.param({"query_id": "q99_fake"}, False, False, id="invalid-query-id"),
        pytest.param({"segment_a": "fake_style"}, False, False, id="nonexistent-segment"),
        pytest.param({"lift": -2.0}, False, True, id="incorrect-lift"),
        pytest.param({"metric": "CTR"}, False, False, id="unsupported-metric"),
        pytest.param({"segment_b": "styling"}, False, False, id="duplicate-segments")
    ]
)
def test_check_claim(valid_claim, changes, expected_numeric, expected_grounding):
    claim = {**valid_claim, **changes}
    result = check_claim(claim)

    assert result["numeric_pass"] is expected_numeric
    assert result["grounding_pass"] is expected_grounding
    assert result["verified"] is (expected_numeric and expected_grounding)
