"""Deterministic cleanup of model output before it is parsed, scored, or returned.

Small models often ignore "no lists or markdown" instructions. Bulleted items lack
terminal punctuation, so sentence-based readability formulas read a whole list as one
very long sentence. Cleaning the text itself (rather than only the scoring) keeps the
saved answer and its scores consistent for every downstream reader.
"""
from __future__ import annotations

import re

_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+(.*\S)\s*$")
_BOLD_RE = re.compile(r"(\*\*|__)(.+?)\1")
_HEADING_RE = re.compile(r"^\s*#{1,6}\s*")


def clean_generated_text(text: str) -> str:
    """Remove markdown emphasis/headings and turn list items into punctuated sentences.

    Plain prose is returned unchanged. Citation markers such as [S1] are preserved.
    """
    text = _BOLD_RE.sub(r"\2", text).replace("`", "")
    output: list[str] = []
    items: list[str] = []

    def flush() -> None:
        if items:
            output.append(" ".join(items))
            items.clear()

    for raw_line in text.splitlines():
        line = _HEADING_RE.sub("", raw_line)
        match = _LIST_ITEM_RE.match(line)
        if match:
            item = match.group(1).strip()
            if item[-1] not in ".!?":
                item += "."
            items.append(item)
        else:
            flush()
            output.append(line.rstrip())
    flush()
    return "\n".join(output).strip()
