"""Show why each revision attempt was accepted or rejected.

Mirrors the real revision loop: model output is cleaned (lists and markdown removed)
before citations are checked and readability is scored.

Run from the repo root:
    uv run --extra retrieval python -m scripts.diagnose_revision "What are common symptoms of asthma?" --level simple
"""
import argparse

from helper_lib import model, revision
from helper_lib.generator import generate_explanation
from helper_lib.readability import assess_level, score_readability
from helper_lib.retrieval import retrieve_passages
from helper_lib.schemas import ExplanationLevel
from helper_lib.text_cleanup import clean_generated_text


def diagnose(question, level, hits, draft, max_attempts=2):
    """Run the revision loop, printing the raw model output and verdict for every attempt."""
    sources = {f"S{i}": hit.passage for i, hit in enumerate(hits, start=1)}
    initial = score_readability(draft.text)
    min_sentences = min(revision.MIN_REVISION_SENTENCES, initial.sentence_count)
    min_words = revision.MIN_LENGTH_RATIO * initial.word_count
    real_generate = revision.generate_text
    attempt = {"n": 0}

    def logged_generate(prompt):
        attempt["n"] += 1
        # The loop sets the sampling temperature before calling generate_text.
        temperature = model._GENERATION_TEMPERATURE.get()
        raw = real_generate(prompt)
        print(f"\n===== Attempt {attempt['n']} (temperature {temperature}) =====")
        print("Feedback sent to the model:")
        feedback = prompt.split("Readability feedback to address:")[1].split("Current draft:")[0]
        print(feedback.strip())
        print("\nRaw model output:\n" + raw)
        cleaned = clean_generated_text(raw)
        if cleaned != raw.strip():
            print("\nAfter cleanup (lists/markdown removed):\n" + cleaned)
        candidate, error = revision._parse_and_validate_revision(cleaned, sources)
        if candidate is None:
            print(f"\nVERDICT: rejected, citation problem: {error}")
            return raw
        scores = score_readability(candidate.text)
        assessment = assess_level(candidate.text, level, scores)
        print(
            f"\nWords {scores.word_count} (guard minimum {min_words:.0f}), "
            f"sentences {scores.sentence_count} (guard minimum {min_sentences}), "
            f"FK {scores.flesch_kincaid_grade}, SMOG {scores.smog_grade}"
        )
        if scores.sentence_count < min_sentences or scores.word_count < min_words:
            print("VERDICT: rejected by the collapsed-revision guard")
        elif assessment.meets_target:
            print("VERDICT: target met")
        else:
            print("VERDICT: scored but target not met:", "; ".join(assessment.reasons))
        return raw

    revision.generate_text = logged_generate
    try:
        return revision.revise_explanation(question, level, draft, hits, max_attempts=max_attempts)
    finally:
        revision.generate_text = real_generate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--level", default="simple", choices=[l.value for l in ExplanationLevel])
    parser.add_argument("--attempts", type=int, default=2)
    args = parser.parse_args()
    level = ExplanationLevel(args.level)
    hits = retrieve_passages(args.question, 1)
    draft = generate_explanation(args.question, level, hits)
    print("Original draft:\n" + draft.text)
    print("Original scores:", score_readability(draft.text).model_dump())
    result = diagnose(args.question, level, hits, draft, args.attempts)
    print(f"\nFINAL: stop_reason={result.stop_reason}, attempts={result.attempts}, "
          f"answer {'unchanged' if result.answer == draft else 'changed'}")


if __name__ == "__main__":
    main()
