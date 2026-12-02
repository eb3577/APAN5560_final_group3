"""Independently audit a completed Step Five evaluation directory."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
from statistics import mean

import textstat


MODES = ("baseline", "improved")
THRESHOLDS = {
    "simple": (4.0, 7.5, 0.00, 0.25),
    "standard": (8.0, 11.5, 0.10, 0.38),
    "advanced": (12.0, float("inf"), 0.20, 1.00),
}
CITATIONS = re.compile(r"(?:\n*\s*Source:\s*|\s*)\[S([^\]]*)\]")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def audit(directory, chunks_path, questions_path=None):
    metadata = json.loads((directory / "metadata.json").read_text())
    payload = chunks_path.read_bytes()
    require(hashlib.sha256(payload).hexdigest() == metadata["chunks_sha256"], "Snapshot mismatch.")
    corpus = {row["chunk_id"]: row for row in json.loads(payload)}
    questions = {row["question_id"]: row for row in rows(questions_path or directory / "questions.jsonl")}
    pairs = rows(directory / "pairs.jsonl")
    with (directory / "manual_review.csv").open(newline="") as stream:
        reviews = list(csv.DictReader(stream))
    require(
        Counter((row["question_id"], row["level"]) for row in pairs)
        == Counter((qid, level) for qid in questions for level in THRESHOLDS),
        "Unexpected pair coverage.",
    )
    expected_reviews = Counter((row["question_id"], row["level"], mode)
                               for row in pairs if row["status"] == "answered" for mode in MODES)
    require(
        Counter((row["question_id"], row["level"], row["mode"]) for row in reviews)
        == expected_reviews, "Unexpected manual review coverage.",
    )
    metrics = ("factual_accuracy", "relevance", "citation_support")
    require(all(int(row[metric]) in range(3) for row in reviews for metric in metrics),
            "Rating outside the rubric scale.")
    totals = {mode: 0 for mode in MODES}
    detailed = []
    for pair in pairs:
        ident = f'{pair["question_id"]}/{pair["level"]}'
        require(all(pair[key] == value for key, value in questions[pair["question_id"]].items()),
                f"Question metadata mismatch: {ident}")
        evidence = [hit["passage"] for hit in pair["evidence"]]
        for passage in evidence:
            original = corpus[passage["chunk_id"]]
            require(all(passage[key] == original[key] for key in ("topic_id", "title", "text"))
                    and passage["source_url"] == original["url"], f"Evidence mismatch: {ident}")
        if pair["status"] != "answered":
            continue
        record = {"question_id": pair["question_id"], "level": pair["level"]}
        for mode in MODES:
            result = pair[mode]
            answer = result["answer"]
            labels = list(dict.fromkeys(CITATIONS.findall(answer["text"])))
            require(bool(labels) and all(label in [str(i) for i in range(1, len(evidence) + 1)]
                                        for label in labels), f"Invalid citation label: {ident}/{mode}")
            cited_ids = [evidence[int(label) - 1]["chunk_id"] for label in labels]
            require(cited_ids == answer["cited_chunk_ids"], f"Citation mapping mismatch: {ident}/{mode}")
            text = CITATIONS.sub("", answer["text"]).strip()
            words = textstat.lexicon_count(text, removepunct=True)
            sentences = textstat.sentence_count(text)
            fk = round(textstat.flesch_kincaid_grade(text), 2) if words >= 5 and sentences >= 1 else None
            smog = round(textstat.smog_index(text), 2) if sentences >= 3 else None
            ratio = round(textstat.difficult_words(text) / words, 3) if words else None
            low, high, min_ratio, max_ratio = THRESHOLDS[pair["level"]]
            meets = (low <= fk <= high and min_ratio <= ratio <= max_ratio) if fk is not None else None
            require(
                (fk, smog, words, sentences, meets)
                == (result["scores"]["flesch_kincaid_grade"], result["scores"]["smog_grade"],
                    result["scores"]["word_count"], result["scores"]["sentence_count"], result["target_met"]),
                f"Metric mismatch: {ident}/{mode}",
            )
            totals[mode] += meets is True
            record[mode] = {"grade": fk, "smog": smog, "difficult_word_ratio": ratio,
                            "target_met": meets, "source_ids": cited_ids}
        detailed.append(record)
    rating_means = {
        mode: {metric: round(mean(int(row[metric]) for row in reviews if row["mode"] == mode), 2)
               for metric in metrics}
        for mode in MODES
    } if reviews else {}
    return {"pairs": len(pairs), "answered_pairs": len(detailed), "review_rows": len(reviews),
            "target_met": totals, "review_means": rating_means, "cases": detailed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results_directory", type=Path)
    parser.add_argument("chunks_json", type=Path)
    parser.add_argument("--questions", type=Path, help="Override the questions JSONL path.")
    args = parser.parse_args()
    print(json.dumps(audit(args.results_directory, args.chunks_json, args.questions), indent=2))
