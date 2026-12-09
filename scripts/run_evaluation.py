"""Run with: python -m scripts.run_evaluation."""
from config import BASE_DIR
from helper_lib.evaluator import run_evaluation


def main():
    run_evaluation(
        BASE_DIR / "evaluation" / "questions.jsonl",
        BASE_DIR / "evaluation" / "results",
    )


if __name__ == "__main__":
    main()
