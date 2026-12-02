"""Unit tests for cleaning model output before parsing and scoring."""
from helper_lib.readability import score_readability
from helper_lib.text_cleanup import clean_generated_text

BULLETED = (
    "Common symptoms of asthma include:\n\n"
    "- Chest tightness\n"
    "- Coughing, especially at night or early morning\n"
    "- Shortness of breath\n"
    "- Wheezing, which makes a whistling sound when you breathe out\n\n"
    "These symptoms can vary in severity [S1]."
)


def test_plain_prose_is_unchanged():
    text = "High blood pressure strains the heart [S1]. Checks matter.\n\nSource: [S1]"
    assert clean_generated_text(text) == text


def test_bullets_become_punctuated_sentences_and_keep_citations():
    cleaned = clean_generated_text(BULLETED)
    assert "- " not in cleaned
    assert "Chest tightness. Coughing, especially at night or early morning." in cleaned
    assert "[S1]" in cleaned


def test_bullets_no_longer_score_as_one_giant_sentence():
    raw = score_readability(BULLETED)
    cleaned = score_readability(clean_generated_text(BULLETED))
    assert raw.sentence_count < cleaned.sentence_count
    assert cleaned.flesch_kincaid_grade < raw.flesch_kincaid_grade


def test_numbered_markdown_items_lose_numbers_and_bold():
    text = "1. **Aura**: Flashes of light appear.\n\n2. **Headache**: Pain can throb."
    cleaned = clean_generated_text(text)
    assert "**" not in cleaned and "1." not in cleaned and "2." not in cleaned
    assert "Aura: Flashes of light appear." in cleaned
    assert "Headache: Pain can throb." in cleaned


def test_cleaning_is_idempotent():
    once = clean_generated_text(BULLETED)
    assert clean_generated_text(once) == once


def test_headings_and_backticks_removed():
    assert clean_generated_text("## Summary\nUse `water` often.") == "Summary\nUse water often."
