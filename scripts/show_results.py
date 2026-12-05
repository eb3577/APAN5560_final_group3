"""Print a per-answer table for an evaluation results folder, with why each answer missed its target.

Run from the repo root:
    uv run python -m scripts.show_results evaluation/results
"""
import json
import sys
from pathlib import Path

from helper_lib.readability import assess_level
from helper_lib.schemas import ExplanationLevel, ReadabilityScores


def main():
    rows = [
        json.loads(line)
        for line in Path(sys.argv[1], "pairs.jsonl").read_text().splitlines()
        if line.strip()
    ]
    print(f'{"id":4} {"level":9} {"FK base":>8} {"FK impr":>8} {"met b/i":>8} {"att":>3} '
          f'{"stop_reason":22} {"changed":>7} {"rev s":>6}  why the improved answer misses (if it does)')
    for row in rows:
        if row["status"] != "answered":
            print(row["question_id"], row["level"], row["status"])
            continue
        base, impr = row["baseline"], row["improved"]
        fk = lambda part: part["scores"]["flesch_kincaid_grade"]
        met = lambda part: {True: "Y", False: "n", None: "-"}[part["target_met"]]
        changed = "yes" if base["answer"]["text"] != impr["answer"]["text"] else "no"
        why = ""
        if impr["target_met"] is not True:
            assessment = assess_level(
                impr["answer"]["text"],
                ExplanationLevel(row["level"]),
                ReadabilityScores(**impr["scores"]),
            )
            why = " | ".join(reason.split(":")[0] for reason in assessment.reasons)
        print(f'{row["question_id"]:4} {row["level"]:9} {fk(base):8} {fk(impr):8} '
              f'{met(base) + "/" + met(impr):>8} {row["revision_attempts"]:>3} '
              f'{row["stop_reason"]:22} {changed:>7} {row["additional_revision_seconds"]:6.1f}  {why}')


if __name__ == "__main__":
    main()
