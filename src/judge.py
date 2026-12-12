
import os
import json

from pathlib import Path
from typing import Annotated
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from google import genai

from insights import MODEL


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/content_evaluation"

load_dotenv(ROOT / ".env")

Score = Annotated[int, Field(ge=1, le=5, strict=True)]


class SampleScore(BaseModel):
    sample_id: str
    factual: Score
    alignment: Score
    natural_thai: Score
    actionability: Score
    explanation: str


class JudgeReport(BaseModel):
    scores: list[SampleScore]


def run_judge():

    samples = json.loads(
        (OUT / "samples.json").read_text(
            encoding="utf-8"
        )
    )

    instructions = (
        ROOT / "prompts/judge.md"
    ).read_text(encoding="utf-8")

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    all_scores = []

    for index in range(0, len(samples), 5):

        batch = samples[index:index + 5]
        batch_number = index // 5 + 1

        path = OUT / f"judge_batch_{batch_number}.json"

        if path.exists():

            saved = json.loads(
                path.read_text(encoding="utf-8")
            )

            scores = saved["scores"]

            print(f"Reusing judge batch {batch_number}")

        else:

            print(f"Evaluating batch {batch_number}")

            prompt = (
                instructions
                + "\n\nSAMPLES:\n"
                + json.dumps(
                    batch,
                    ensure_ascii=False,
                    indent=2
                )
            )

            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config={
                    "temperature": 0.1,
                    "response_mime_type": "application/json",
                    "response_json_schema":
                        JudgeReport.model_json_schema()
                }
            )

            report = JudgeReport.model_validate_json(
                response.text
            )

            scores = [
                score.model_dump()
                for score in report.scores
            ]

            expected = {
                sample["sample_id"] for sample in batch
            }

            received = {
                score["sample_id"] for score in scores
            }

            if received != expected or len(scores) != len(batch):
                raise ValueError("Judge returned incorrect sample IDs")

            usage = response.usage_metadata

            path.write_text(
                json.dumps({
                    "scores": scores,
                    "total_tokens":
                        usage.total_token_count if usage else None
                }, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )

        all_scores.extend(scores)

    (OUT / "judge_scores.json").write_text(
        json.dumps(
            all_scores,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print(f"Evaluated {len(all_scores)} samples")


if __name__ == "__main__":
    run_judge()
