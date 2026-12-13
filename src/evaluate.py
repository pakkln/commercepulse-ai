
import argparse
import json
import time
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
RUNS = 3
ORIGINAL_DIR = ROOT / "results" / "evaluation"
RESCORED_DIR = ROOT / "results" / "evaluation_rescored"
PROTECTED_DIRS = tuple(
    ROOT / "results" / name
    for name in ("evaluation", "content_evaluation", "efficiency", "development")
)

PATTERN_QUERIES = {
    "P1": "q03_fashion_style",
    "P2": "q04_livestream_slot",
    "P3": "q05_voucher",
    "P4": "q06_lifestyle_style",
    "P5": "q07_video_duration"
}

SEGMENT_ALIASES = {
    "post_hour 20–22 inclusive": "evening",
    "other hours": "other_hours",
    "other styles": "other_styles",
    "duration_sec <= 30": "30s_or_less",
    "duration_sec > 30": "over_30s"
}

DECOY_QUERIES = {
    "q08_weekday",
    "q09_thumbnail"
}


def load_answer_key():

    path = ROOT / "data" / "answer_key.json"

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def normalize_segment(segment):

    return SEGMENT_ALIASES.get(segment, segment)


def matches_pattern(claim, pattern):

    expected_a = normalize_segment(
        pattern["segment_a"]
    )

    context_matches = (
        claim["query_id"] == PATTERN_QUERIES[pattern["id"]]
        and claim["category"] == pattern["category"]
        and claim["metric"] == pattern["metric"]
    )

    forward = (
        claim["segment_a"] == expected_a
        and claim["segment_b"] != expected_a
        and claim["lift"] > 0
    )

    reverse = (
        claim["segment_a"] != expected_a
        and claim["segment_b"] == expected_a
        and claim["lift"] < 0
    )

    return context_matches and (forward or reverse)


def calculate_recall(checked_report, answer_key):

    found = set()

    for item in checked_report["checked_claims"]:

        if not item["verified"]:
            continue

        for pattern in answer_key["patterns"]:

            if matches_pattern(item["claim"], pattern):
                found.add(pattern["id"])

    return {
        "patterns_found": sorted(found),
        "patterns_missing": sorted(
            set(PATTERN_QUERIES) - found
        ),
        "insight_recall": (
            len(found) / len(answer_key["patterns"])
        )
    }


def calculate_false_insight_rate(report):

    claims = report["insights"]

    if not claims:
        return None

    false_claims = sum(
        claim["query_id"] in DECOY_QUERIES
        for claim in claims
    )

    return false_claims / len(claims)


def evaluate_report(report):

    from checker import check_report

    start = time.perf_counter()

    answer_key = load_answer_key()
    checked = check_report(report)

    recall = calculate_recall(
        checked,
        answer_key
    )

    checker_runtime = time.perf_counter() - start

    return {
        "prompt_version": report["prompt_version"],
        "total_claims": len(report["insights"]),
        **recall,
        "false_insight_rate":
            calculate_false_insight_rate(report),
        "numeric_accuracy":
            checked["numeric_accuracy"],
        "grounding_rate":
            checked["grounding_rate"],
        "verification_rate":
            checked["verification_rate"],
        "insight_runtime_sec":
            report["runtime_sec"],
        "checker_runtime_sec":
            round(checker_runtime, 3),
        "total_runtime_sec":
            round(
                report["runtime_sec"]
                + checker_runtime,
                3
            ),
        "input_tokens":
            report["input_tokens"],
        "output_tokens":
            report["output_tokens"],
        "total_tokens":
            report["total_tokens"]
    }


def average_metric(runs, metric):

    values = [
        run[metric]
        for run in runs
        if run[metric] is not None
    ]

    return mean(values) if values else None


def paths_overlap(first, second):

    return (
        first == second
        or first in second.parents
        or second in first.parents
    )


def run_evaluation(
    input_dir=ORIGINAL_DIR,
    output_dir=RESCORED_DIR,
    *,
    generate_missing=False
):

    input_dir = Path(input_dir).resolve()
    output_dir = Path(output_dir).resolve()

    if paths_overlap(input_dir, output_dir):
        raise ValueError("Input and output directories must be separate")

    if any(
        paths_overlap(output_dir, path.resolve())
        for path in PROTECTED_DIRS
    ):
        raise ValueError("Cannot write to protected results directories")

    if generate_missing and paths_overlap(output_dir, RESCORED_DIR.resolve()):
        raise ValueError("Generation requires a separate output directory from re-scoring")

    saved_reports = {}

    for version in ("v1", "v2"):
        for index in range(1, RUNS + 1):
            path = input_dir / f"{version}_run_{index}.json"

            if path.exists():
                saved_reports[version, index] = json.loads(
                    path.read_text(encoding="utf-8")
                )["report"]
            elif not generate_missing:
                raise FileNotFoundError(f"Missing saved report: {path}")

    output_dir.mkdir(parents=True, exist_ok=True)

    summaries = {}

    metrics = [
        "insight_recall",
        "false_insight_rate",
        "numeric_accuracy",
        "grounding_rate",
        "verification_rate",
        "total_runtime_sec",
        "total_tokens"
    ]

    for version in ("v1", "v2"):

        runs = []

        for index in range(1, RUNS + 1):

            path = output_dir / f"{version}_run_{index}.json"

            if (version, index) in saved_reports:

                report = saved_reports[version, index]

                print(f"Reusing {version} run {index}")

            else:

                from insights import generate_insights

                print(f"Generating {version} run {index}")

                report = generate_insights(version)

            result = evaluate_report(report)

            runs.append(result)

            path.write_text(
                json.dumps(
                    {
                        "report": report,
                        "evaluation": result
                    },
                    indent=2,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            print(json.dumps(
                result,
                indent=2,
                ensure_ascii=False
            ))

        summaries[version] = {
            "runs": len(runs),
            "mean_metrics": {
                metric: average_metric(runs, metric)
                for metric in metrics
            },
            "individual_runs": runs
        }

    summary_path = output_dir / "summary.json"

    summary_path.write_text(
        json.dumps(
            summaries,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\nEVALUATION SUMMARY")

    print(json.dumps(
        {
            version: data["mean_metrics"]
            for version, data in summaries.items()
        },
        indent=2
    ))

    return summaries


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=ORIGINAL_DIR)
    parser.add_argument("--output-dir", type=Path, default=RESCORED_DIR)
    parser.add_argument("--generate-missing", action="store_true")
    args = parser.parse_args()

    run_evaluation(
        args.input_dir,
        args.output_dir,
        generate_missing=args.generate_missing
    )


if __name__ == "__main__":
    main()
