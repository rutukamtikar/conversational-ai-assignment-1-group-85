"""Input validation, response-policy rules and output validation (L2: controlled outputs)."""
from __future__ import annotations
import re
from . import config

CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

CHEM_WORDS = re.compile(
    r"\b(pesticides?|insecticides?|fungicides?|herbicides?|fertili[sz]ers?|urea|dap|"
    r"chemicals?|spray(ing)?|weedicides?)\b", re.I)
DOSE_WORDS = re.compile(
    r"\b(how much|how many|dose|dosage|dosages|quantity|quantities|ratio|mix|mixing|"
    r"per acre|per hectare|per litre|per liter|ml|kg|grams?|which|recommend\w*|best)\b", re.I)


def validate_input(text: str) -> tuple[bool, str, str]:
    """Return (ok, cleaned_text, error_message)."""
    if text is None:
        return False, "", "I did not receive any text. Please type your question."
    cleaned = CONTROL_CHARS.sub("", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return False, "", "Your message is empty. Please type a question about a crop, e.g. 'When is wheat sown?'"
    if len(cleaned) > config.MAX_INPUT_CHARS:
        return False, cleaned[: config.MAX_INPUT_CHARS], (
            f"Your message is too long ({len(cleaned)} characters; the limit is "
            f"{config.MAX_INPUT_CHARS}). Please shorten it to one clear question.")
    if not re.search(r"[A-Za-z]", cleaned):
        return False, cleaned, "I could not read any words in your message. Please ask in English words."
    return True, cleaned, ""


def is_prescriptive(text: str) -> bool:
    """True when the user asks for a chemical product, dose or quantity recommendation.
    This assistant is informational only, so such requests are declined."""
    return bool(CHEM_WORDS.search(text) and DOSE_WORDS.search(text))


def validate_answer(sentences: list[tuple[str, int]], n_sources: int) -> tuple[bool, str]:
    """Every answer sentence must carry a citation that points at a retrieved source."""
    if not sentences:
        return False, "no sentences"
    for text, ref in sentences:
        if not text.strip():
            return False, "empty sentence"
        if not (1 <= ref <= n_sources):
            return False, f"sentence cites missing source [{ref}]"
    return True, "ok"
