
from checker import check_claim


valid_claim = {
    "claim": "Fashion styling has a higher CVR than showcase.",
    "category": "Fashion",
    "metric": "CVR",
    "segment_a": "styling",
    "segment_b": "showcase",
    "value_a": 0.1135,
    "value_b": 0.0779,
    "lift": (0.1135 - 0.0779) / 0.0779,
    "query_id": "q03_fashion_style"
}


tests = [
    (
        "Valid claim",
        {},
        True,
        True
    ),
    (
        "Incorrect number",
        {"value_a": 0.5},
        False,
        True
    ),
    (
        "Incorrect category",
        {"category": "All"},
        True,
        False
    ),
    (
        "Invalid query ID",
        {"query_id": "q99_fake"},
        False,
        False
    ),
    (
        "Nonexistent segment",
        {"segment_a": "fake_style"},
        False,
        False
    ),
    (
        "Incorrect lift",
        {"lift": 0.9},
        False,
        True
    ),
    (
        "Unsupported metric",
        {"metric": "CTR"},
        False,
        False
    ),
    (
        "Duplicate segments",
        {"segment_b": "styling"},
        False,
        False
    )
]


def run_tests():

    cache = {}

    for name, changes, expected_numeric, expected_grounding in tests:

        claim = {
            **valid_claim,
            **changes
        }

        result = check_claim(claim, cache)

        assert result["numeric_pass"] == expected_numeric, name

        assert result["grounding_pass"] == expected_grounding, name

        print(f"PASS: {name}")

    print(f"\nAll {len(tests)} tests passed.")


if __name__ == "__main__":
    run_tests()
