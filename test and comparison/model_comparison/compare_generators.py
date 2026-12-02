"""Evaluate a second generator against saved baseline drafts and passages."""

import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
from time import perf_counter

from helper_lib.errors import InvalidGeneratedAnswer
from helper_lib.generator import generate_explanation
from helper_lib.readability import assess_level, score_readability
from helper_lib.schemas import ExplanationLevel, RetrievedPassage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot_directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--question-ids", nargs="+", required=True)
    args = parser.parse_args()
    metadata = json.loads((args.pilot_directory / "metadata.json").read_text())
    model_path = Path(os.environ["GENERATION_MODEL"])
    if not model_path.is_dir() or model_path.parent.name != "snapshots":
        parser.error("GENERATION_MODEL must be a local Hugging Face snapshot directory.")
    expected = {
        "GENERATION_DEVICE": metadata["generation_device"],
        "GENERATION_MAX_NEW_TOKENS": str(metadata["generation_max_new_tokens"]),
    }
    if any(os.environ.get(key) != value for key, value in expected.items()):
        parser.error("Set the generation device and token cap to match the saved pilot.")
    if version("textstat") != metadata["textstat"]:
        parser.error("Use the same textstat version as the saved pilot.")
    inputs = [json.loads(line) for line in (args.pilot_directory / "pairs.jsonl").read_text().splitlines()]
    chosen = [row for row in inputs if row["question_id"] in args.question_ids]
    wanted = {(qid, level.value) for qid in args.question_ids for level in ExplanationLevel}
    if len(chosen) != len(wanted) or {(r["question_id"], r["level"]) for r in chosen} != wanted:
        parser.error("Saved pilot is missing a requested question or level.")
    if any(row["status"] != "answered" for row in chosen):
        parser.error("Comparison subset must have a recorded original draft in every case.")

    meta = {
        **metadata,
        "original_model": metadata["generation_model"],
        "original_revision": metadata["generation_revision"],
        "candidate_model": args.candidate,
        "candidate_revision": model_path.name,
        "compared_question_ids": args.question_ids,
        "comparison": "Initial drafts only. Both use the original level prompt and saved evidence.",
    }
    args.output.with_name("metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    with args.output.open("w", encoding="utf-8") as stream:
        for row in chosen:
            level = ExplanationLevel(row["level"])
            evidence = [RetrievedPassage.model_validate(item) for item in row["evidence"]]
            start = perf_counter()
            try:
                draft = generate_explanation(row["question"], level, evidence)
            except InvalidGeneratedAnswer as exc:
                candidate = {"status": "invalid_citations", "error": str(exc)}
            else:
                if draft.text:
                    scores = score_readability(draft.text)
                    candidate = {
                        "status": "answered",
                        "answer": draft.model_dump(mode="json"),
                        "scores": scores.model_dump(mode="json"),
                        "target_met": assess_level(draft.text, level, scores).meets_target,
                    }
                else:
                    candidate = {"status": "insufficient_sources"}
            candidate["generation_seconds"] = round(perf_counter() - start, 3)
            result = {
                "question_id": row["question_id"],
                "question": row["question"],
                "level": row["level"],
                "reference_points": row["reference_points"],
                "evidence": row["evidence"],
                "original": dict(row["baseline"], generation_seconds=row["baseline_generation_seconds"]),
                "candidate": candidate,
            }
            print(json.dumps(result, ensure_ascii=False), file=stream, flush=True)
            print(row["question_id"], level.value, candidate["status"], flush=True)


if __name__ == "__main__":
    main()
