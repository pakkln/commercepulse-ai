
import csv
import json
import argparse

from pathlib import Path
from statistics import correlation, mean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "content_evaluation"
RESCORED_OUT = ROOT / "results" / "content_evaluation_v2"

CRITERIA = [
    "factual",
    "alignment",
    "natural_thai",
    "actionability"
]


def save_json(path, data):

    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def load_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def prepare_samples():

    from brief import generate_brief
    from checker import check_report
    from catalog import collect_catalog

    OUT.mkdir(parents=True, exist_ok=True)

    source = load_json(
        ROOT / "results/evaluation/v1_run_2.json"
    )

    checked = check_report(source["report"])

    catalog = collect_catalog()

    products = {
        p["product_id"]: p
        for p in catalog["products"]
    }

    vouchers = {
        v["voucher_id"]: v
        for v in catalog["vouchers"]
    }

    samples = {"FMCG": [], "Fashion": []}

    for run in range(1, 5):

        path = OUT / f"brief_run_{run}.json"

        if path.exists():
            report = load_json(path)
            print(f"Reusing brief run {run}")

        else:
            print(f"Generating brief run {run}")
            report = generate_brief(checked)
            save_json(path, report)

        print(
            "Structural validation:",
            report["validation_pass"]
        )

        briefs = {
            b["category"]: b
            for b in report["campaign_briefs"]
        }

        insights = {
            i["insight_id"]: i
            for i in report["verified_insights"]
        }

        for hook in report["hooks"]:

            category = hook["category"]

            samples[category].append({
                "source_run": run,
                "hook": hook,
                "product": products.get(hook["product_id"]),
                "voucher": vouchers.get(hook["voucher_id"]),
                "insight": insights.get(hook["insight_id"]),
                "campaign_brief": briefs.get(category),
                "source_validation_pass":
                    report["validation_pass"]
            })

    if any(len(items) < 10 for items in samples.values()):
        raise ValueError("Insufficient samples for balanced evaluation")

    selected = samples["FMCG"][:10] + samples["Fashion"][:10]

    for index, sample in enumerate(selected, start=1):
        sample["sample_id"] = f"S{index:02d}"

    save_json(OUT / "samples.json", selected)

    human_path = OUT / "human_scores.csv"

    if not human_path.exists():

        with human_path.open(
            "w", encoding="utf-8", newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=["sample_id", *CRITERIA]
            )

            writer.writeheader()

            for sample in selected:

                writer.writerow({
                    "sample_id": sample["sample_id"],
                    **{criterion: "" for criterion in CRITERIA}
                })

    print(f"\nPrepared {len(selected)} evaluation samples")


def criterion_agreement(human, judge):

    differences = [j - h for h, j in zip(human, judge)]
    constant = []
    if len(set(human)) == 1:
        constant.append("human")
    if len(set(judge)) == 1:
        constant.append("judge")

    return {
        "exact_match_rate": mean(d == 0 for d in differences),
        "within_one_point_rate": mean(abs(d) <= 1 for d in differences),
        "mean_signed_difference": mean(differences),
        "pearson_correlation": None if constant else correlation(human, judge),
        "correlation_note": (
            "undefined: " + " and ".join(constant) + " gave constant scores"
            if constant else None
        )
    }


def summarize():

    samples = load_json(OUT / "samples.json")
    judge = load_json(OUT / "judge_scores.json")

    with (OUT / "human_scores.csv").open(
        encoding="utf-8"
    ) as file:

        human = list(csv.DictReader(file))

    expected_ids = {
        sample["sample_id"] for sample in samples
    }

    if len(samples) != 20 or len(expected_ids) != 20 or len(human) != 20 or len(judge) != 20:
        raise ValueError("Exactly 20 scores required")

    human_map = {
        row["sample_id"]: row for row in human
    }

    judge_map = {
        row["sample_id"]: row for row in judge
    }

    if set(human_map) != expected_ids:
        raise ValueError("Human sample IDs do not match")

    if set(judge_map) != expected_ids:
        raise ValueError("Judge sample IDs do not match")

    human_scores = []
    judge_scores = []
    agreements = []
    detailed = []

    for sample_id in sorted(expected_ids):

        h = {
            c: int(human_map[sample_id][c])
            for c in CRITERIA
        }

        j = {
            c: int(judge_map[sample_id][c])
            for c in CRITERIA
        }

        if any(
            score not in range(1, 6)
            for score in [*h.values(), *j.values()]
        ):
            raise ValueError("Scores must be between 1 and 5")

        human_avg = mean(h.values())
        judge_avg = mean(j.values())

        agreement = abs(human_avg - judge_avg) <= 1

        human_scores.append(human_avg)
        judge_scores.append(judge_avg)
        agreements.append(agreement)

        detailed.append({
            "sample_id": sample_id,
            "human": h,
            "judge": j,
            "human_average": human_avg,
            "judge_average": judge_avg,
            "absolute_difference":
                abs(human_avg - judge_avg),
            "agreement": agreement
        })

    result = {
        "sample_count": len(samples),
        "human_quality_score": mean(human_scores),
        "llm_quality_score": mean(judge_scores),
        "human_llm_agreement": mean(agreements),
        "mean_absolute_difference": mean(
            abs(h - j)
            for h, j in zip(human_scores, judge_scores)
        ),
        "human_criterion_means": {
            c: mean(int(row[c]) for row in human)
            for c in CRITERIA
        },
        "judge_criterion_means": {
            c: mean(int(row[c]) for row in judge)
            for c in CRITERIA
        },
        "individual_scores": detailed
    }

    result["criterion_agreement"] = {
        c: criterion_agreement(
            [row["human"][c] for row in detailed],
            [row["judge"][c] for row in detailed]
        )
        for c in CRITERIA
    }

    if RESCORED_OUT.resolve() != ROOT.resolve() / "results" / "content_evaluation_v2":
        raise ValueError("Content evaluation output directory must not be redirected")
    if (RESCORED_OUT / "summary.json").is_symlink():
        raise ValueError("Content evaluation summary must not be redirected")
    RESCORED_OUT.mkdir(parents=True, exist_ok=True)
    save_json(RESCORED_OUT / "summary.json", result)
    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False
    ))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=('prepare', 'summarize'))
    args = parser.parse_args(argv)
    actions = {
        "prepare": prepare_samples,
        "summarize": summarize,
    }
    actions[args.mode]()


if __name__ == "__main__":
    main()
