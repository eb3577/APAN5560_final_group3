"""Compare an initial RAG draft with its readability-revised version."""

from importlib.metadata import version
import json
import os
from pathlib import Path
from time import perf_counter

from config import ARTIFACT_DIR, GENERATION_MODEL
from .errors import InvalidGeneratedAnswer
from .generator import generate_explanation
from .model import DEFAULT_MODEL, DEFAULT_REVISION
from .readability import assess_level, format_grade_target, score_readability
from .retrieval import retrieve_passages
from .revision import retry_temperature, revise_explanation
from .schemas import ExplanationLevel


def _evaluate_pair(case, level, hits, retrieval_seconds):
    question = case["question"]
    start = perf_counter()
    try:
        draft = generate_explanation(question, level, hits)
    except InvalidGeneratedAnswer as exc:
        return {"status": "invalid_baseline", "error": str(exc)}
    baseline_seconds = perf_counter() - start
    if not draft.text:
        return {"status": "insufficient_sources", "baseline_seconds": baseline_seconds}

    baseline_scores = score_readability(draft.text)
    baseline_assessment = assess_level(draft.text, level, baseline_scores)
    start = perf_counter()
    print(f"{case['question_id']} {level.value}: baseline ready, checking revision", flush=True)
    revision = revise_explanation(question, level, draft, hits)
    return {
        "status": "answered",
        "baseline": {
            "answer": draft.model_dump(mode="json"),
            "scores": baseline_scores.model_dump(mode="json"),
            "target_met": baseline_assessment.meets_target,
        },
        "improved": {
            "answer": revision.answer.model_dump(mode="json"),
            "scores": revision.final_scores.model_dump(mode="json"),
            "target_met": revision.assessment.meets_target,
        },
        "retrieval_seconds": round(retrieval_seconds, 3),
        "baseline_generation_seconds": round(baseline_seconds, 3),
        "additional_revision_seconds": round(perf_counter() - start, 3),
        "revision_attempts": revision.attempts,
        "stop_reason": revision.stop_reason,
    }


def run_evaluation(questions_path: Path, results_dir: Path) -> None:
    cases = [json.loads(line) for line in questions_path.read_text().splitlines() if line.strip()]
    if not cases or len({case["question_id"] for case in cases}) != len(cases):
        raise ValueError("Provide test questions with unique IDs.")
    embedding = json.loads((ARTIFACT_DIR / "embedding_report.json").read_bytes())
    model = GENERATION_MODEL or DEFAULT_MODEL
    metadata = {
        "question_count": len(cases),
        "levels": [level.value for level in ExplanationLevel],
        "generation_model": model,
        "generation_device": os.environ.get("GENERATION_DEVICE", "cpu"),
        "generation_max_new_tokens": int(os.environ.get("GENERATION_MAX_NEW_TOKENS", "512")),
        "generation_revision": DEFAULT_REVISION if model == DEFAULT_MODEL else None,
        "embedding_model": embedding["model"],
        "embedding_revision": embedding["model_revision"],
        "chunks_sha256": embedding["input_sha256"],
        "generation_seed": int(os.environ.get("GENERATION_SEED", "0")),
        # Default max_attempts is 2: attempt 1 is greedy, attempt 2 samples.
        "revision_temperatures": [retry_temperature(attempt) for attempt in (1, 2)],
        "retrieval_top_k": 1,
        "reranking": False,
        "readability_targets": {level.value: format_grade_target(level) for level in ExplanationLevel},
        "textstat": version("textstat"),
        "design": "One common retrieved passage and initial draft per question and level.",
    }
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    with (results_dir / "pairs.jsonl").open("w", encoding="utf-8") as stream:
        for case in cases:
            start = perf_counter()
            hits = retrieve_passages(case["question"], 1)
            elapsed = perf_counter() - start
            evidence = [hit.model_dump(mode="json") for hit in hits]
            for level in ExplanationLevel:
                pair = _evaluate_pair(case, level, hits, elapsed)
                row = {**case, "level": level.value, "evidence": evidence, **pair}
                print(json.dumps(row, ensure_ascii=False), file=stream, flush=True)
                print(f"{case['question_id']} {level.value}: {pair['status']}", flush=True)
