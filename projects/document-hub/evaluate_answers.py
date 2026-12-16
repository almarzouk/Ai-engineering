"""Re-run the actual extractive answer path against frozen reference cases."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path

import psycopg

from answer import answer
from evaluate_search import prepare

DATA = Path(__file__).resolve().parents[2] / "datasets" / "evaluation" / "grounded-answers.json"
MINIMUMS = {"grounded": 1.0, "abstention": 1.0}


def check_fixture(fixture: dict) -> None:
    seen_sources = set()
    seen_questions = set()
    for name in ("development", "holdout"):
        sample = fixture["splits"][name]
        sources = {item["file"] for item in sample["passages"]}
        if not sources or sources & seen_sources:
            raise ValueError("Both splits need distinct source documents")
        seen_sources.update(sources)
        identifiers = {item["id"] for item in sample["passages"]}
        if len(identifiers) != len(sample["passages"]):
            raise ValueError("Duplicate passage identifier in split")
        for question in sample["questions"]:
            if question["id"] in seen_questions:
                raise ValueError("Duplicate question identifier")
            seen_questions.add(question["id"])
            if question["reference"] is not None and question["reference"] not in identifiers:
                raise ValueError("Question references an unknown passage")


def classify_result(question: dict, response: dict, passages: dict) -> tuple[str, bool]:
    reference = question["reference"]
    if reference is None:
        return "abstention", response == {"status": "insufficient_evidence"}
    if response.get("status") != "answered":
        return "grounded", False
    passage = passages[reference]
    citation = {"chunk_id": reference, "file": passage["file"], "page": passage["page"]}
    quote = response.get("quote", "")
    return "grounded", (
        response.get("citation") == citation and isinstance(quote, str)
        and bool(quote.strip()) and quote in passage["text"] and question["required"] in quote
    )


def evaluate(connection, fixture: dict, split: str, *, maximum_distance: float = 0.6) -> dict:
    check_fixture(fixture)
    sample = fixture["splits"][split]
    passages = {item["id"]: item for item in sample["passages"]}
    prepare(connection, sample["passages"], tenant=split)
    metrics = {name: {"passed": 0, "total": 0} for name in MINIMUMS}
    failures = []
    for question in sample["questions"]:
        output = answer(connection, split, question["question"], maximum_distance=maximum_distance)
        name, passed = classify_result(question, output, passages)
        metrics[name]["passed"] += int(passed)
        metrics[name]["total"] += 1
        if not passed:
            failures.append({"id": question["id"], "slice": name, "actual_status": output["status"]})
    rejected = [
        name for name, minimum in MINIMUMS.items()
        if not metrics[name]["total"] or metrics[name]["passed"] / metrics[name]["total"] < minimum
    ]
    return {
        "dataset": fixture["version"], "split": split, "maximum_distance": maximum_distance,
        "metrics": metrics, "failures": failures, "rejected_slices": rejected,
    }


def main():
    parser = ArgumentParser()
    parser.add_argument("--split", choices=("development", "holdout"), default="holdout")
    parser.add_argument("--maximum-distance", type=float, default=0.6)
    args = parser.parse_args()
    dsn = os.environ.get("ACADEMY_PGVECTOR_DSN")
    if not dsn:
        parser.exit(2, "Set ACADEMY_PGVECTOR_DSN to an isolated lab database\n")
    try:
        fixture = json.loads(DATA.read_text(encoding="utf-8"))
        with psycopg.connect(dsn) as connection:
            result = evaluate(connection, fixture, args.split, maximum_distance=args.maximum_distance)
    except (ValueError, OSError, psycopg.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))
    if result["rejected_slices"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
