
import json
import time
import argparse

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/efficiency"


def save(name, data):

    OUT.mkdir(parents=True, exist_ok=True)

    (OUT / name).write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def automated_benchmark():

    from insights import generate_insights
    from checker import check_report
    from brief import generate_brief

    start = time.perf_counter()

    insights = generate_insights("v1")
    checked = check_report(insights)
    brief = generate_brief(checked)

    elapsed = time.perf_counter() - start

    result = {
        "prompt_version": "v1",
        "pipeline_runtime_sec": round(elapsed, 3),
        "insight_runtime_sec": insights["runtime_sec"],
        "brief_runtime_sec": brief["runtime_sec"],
        "insight_tokens": insights["total_tokens"],
        "brief_tokens": brief["total_tokens"],
        "verified_claims": checked["verified_claims"],
        "brief_validation_pass": brief["validation_pass"],
        "campaign_briefs": len(brief["campaign_briefs"]),
        "content_hooks": len(brief["hooks"])
    }

    save("automated.json", result)
    save("benchmark_insights.json", insights)
    save("benchmark_checked.json", checked)
    save("benchmark_brief.json", brief)

    print(json.dumps(result, indent=2))


def manual_benchmark():

    input("Press Enter when ready to begin the manual report.")

    start = time.perf_counter()

    input("Press Enter after completing the manual report.")

    elapsed = time.perf_counter() - start

    result = {
        "manual_runtime_sec": round(elapsed, 3)
    }

    save("manual.json", result)

    print(json.dumps(result, indent=2))


def compare():

    automated = json.loads(
        (OUT / "automated.json").read_text()
    )

    manual = json.loads(
        (OUT / "manual.json").read_text()
    )

    manual_time = manual["manual_runtime_sec"]
    automated_time = automated["pipeline_runtime_sec"]

    if manual_time <= 0 or automated_time <= 0:
        raise ValueError("Invalid benchmark duration")

    result = {
        **automated,
        **manual,
        "total_tokens": (
            automated["insight_tokens"]
            + automated["brief_tokens"]
        ),
        "time_saved_sec": manual_time - automated_time,
        "time_reduction_percent": (
            (manual_time - automated_time)
            / manual_time * 100
        ),
        "speedup": manual_time / automated_time
    }

    save("summary.json", result)

    print(json.dumps(result, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=('auto', 'manual', 'compare'))
    args = parser.parse_args(argv)
    actions = {
        "auto": automated_benchmark,
        "manual": manual_benchmark,
        "compare": compare,
    }
    actions[args.mode]()


if __name__ == "__main__":
    main()
