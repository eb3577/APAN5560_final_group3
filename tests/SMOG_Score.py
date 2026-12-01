"""
I almost always run my code through an ipynb file, which i included
as SMOG_Analysis.ipynb.
If you don't want to run it in console, it is the SMOG_Analysis.ipynb, it comes
 with more user tests and tables for score readability.  Otherwise below is
 the terminal entries

Install:
    pip install pandas cmudict

Run:
    SMOG_Score.py
"""

import math
import re
import pandas as pd
import cmudict

DATA_PATH = "onestopenglish.csv"
LEVELS = ["elementary", "intermediate", "advanced"]
PRONUNCIATIONS = cmudict.dict()

def count_syllables(word):
    """Count syllables using CMU pronunciation data, with a simple fallback."""
    cleaned = re.sub(r"[^a-z']", "", word.lower()).strip("'")
    if not cleaned:
        return 0

    if cleaned in PRONUNCIATIONS:
        counts = [
            sum(1 for phoneme in pronunciation if phoneme[-1:].isdigit())
            for pronunciation in PRONUNCIATIONS[cleaned]
        ]
        return min(counts)

    # Fallback estimate for words missing from the pronunciation dictionary.
    word_only = re.sub(r"[^a-z]", "", cleaned)
    vowel_groups = len(re.findall(r"[aeiouy]+", word_only))
    if word_only.endswith("e") and not word_only.endswith(("le", "ye")) and vowel_groups > 1:
        vowel_groups -= 1
    return max(1, vowel_groups)


def calculate_smog(text):
    """Return SMOG grade estimate and its component counts."""
    words = re.findall(r"\b[A-Za-z]+(?:['’][A-Za-z]+)?\b", str(text))
    sentences = [
        sentence for sentence in re.split(r"(?<=[.!?])\s+", str(text).strip())
        if re.search(r"[A-Za-z]", sentence)
    ]

    sentence_count = len(sentences)
    if sentence_count == 0:
        return {
            "smog_score": None,
            "word_count": len(words),
            "polysyllabic_words": 0,
            "sentence_count": 0,
            "reliability_note": "Unable to score: no sentences detected"
        }

    polysyllabic_count = sum(count_syllables(word) >= 3 for word in words)
    score = 1.043 * math.sqrt(polysyllabic_count * 30 / sentence_count) + 3.1291

    return {
        "smog_score": round(score, 2),
        "word_count": len(words),
        "polysyllabic_words": polysyllabic_count,
        "sentence_count": sentence_count,
        "reliability_note": (
            "Standard 30-sentence guideline met"
            if sentence_count >= 30
            else "Estimate: fewer than 30 sentences"
        )
    }


def load_and_score_dataset(path=DATA_PATH):
    data = pd.read_csv(path)
    required = {"article_id", "level", "text"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")

    metrics = data["text"].apply(calculate_smog).apply(pd.Series)
    return pd.concat([data, metrics], axis=1)


def build_level_profile(scored_data):
    return (
        scored_data.groupby("level")["smog_score"]
        .mean()
        .reindex(LEVELS)
        .round(2)
        .to_dict()
    )


def recommend_level(text, level_profile):
    """Map a text's SMOG score to the nearest dataset reading-level average."""
    score = calculate_smog(text)["smog_score"]
    if score is None:
        return None
    return min(
        LEVELS,
        key=lambda level: abs(score - level_profile[level])
    )


def get_article_version(scored_data, article_id, level):
    """Retrieve the same article rewritten at the requested dataset level."""
    matches = scored_data[
        (scored_data["article_id"] == article_id) &
        (scored_data["level"].str.lower() == level.lower())
    ]
    if matches.empty:
        raise KeyError(f"No version found for article_id={article_id!r}, level={level!r}")
    return matches.iloc[0]


def apply_user_feedback(current_level, feedback):
    """
    Adapt the preferred level:
      too_easy -> move one level more advanced
      too_hard -> move one level simpler
      just_right -> keep current level
    """
    if current_level not in LEVELS:
        raise ValueError(f"current_level must be one of {LEVELS}")

    feedback = feedback.strip().lower()
    index = LEVELS.index(current_level)

    if feedback == "too_easy":
        index = min(index + 1, len(LEVELS) - 1)
    elif feedback == "too_hard":
        index = max(index - 1, 0)
    elif feedback == "just_right":
        pass
    else:
        raise ValueError("Feedback must be too_easy, too_hard, or just_right")

    return LEVELS[index]


def feedback_loop(scored_data, article_id, preferred_level, feedback=None):
    """
    Return the article version at the user's current or adjusted level.
    In a deployed assistant, persist preferred_level in the user's profile
    after the user explicitly gives feedback.
    """
    new_level = (
        apply_user_feedback(preferred_level, feedback)
        if feedback else preferred_level
    )
    article = get_article_version(scored_data, article_id, new_level)

    return {
        "article_id": article_id,
        "previous_level": preferred_level,
        "feedback": feedback,
        "recommended_level": new_level,
        "smog_score": article["smog_score"],
        "text": article["text"],
        "reliability_note": article["reliability_note"]
    }


if __name__ == "__main__":
    scored = load_and_score_dataset()
    scored.to_csv("onestopenglish_smog_scores.csv", index=False)

    profile = build_level_profile(scored)
    print("Average SMOG scores by dataset level:")
    print(profile)

    # Example: show the elementary version of an article, then adapt
    # upward after the user says the explanation was too easy.
    example_id = scored.iloc[0]["article_id"]
    result = feedback_loop(
        scored,
        article_id=example_id,
        preferred_level="elementary",
        feedback="too_easy"
    )
    print("\nFeedback-loop example:")
    print({key: value for key, value in result.items() if key != "text"})
    print("\nAdapted text:\n", result["text"])
