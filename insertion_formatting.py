"""Local, conservative formatting at an editor's insertion point."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

INSERTION_MODES = ("auto", "standalone", "insert", "casual")
ABBREVIATIONS = frozenset(
    {"etc.", "e.g.", "i.e.", "mr.", "mrs.", "ms.", "dr.", "prof.", "sr.", "jr.", "st.", "vs."}
)
CONTINUING_ABBREVIATIONS = ABBREVIATIONS - {"etc."}

# Empty rich-text paragraphs may contain caret anchors or object placeholders.
_EDITOR_ANCHORS = str.maketrans(
    "",
    "",
    "\u200b\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2060\u2066\u2067\u2068\u2069\ufeff\ufffc",
)


def visible_context(text: str) -> str:
    normalized = (
        text.translate(_EDITOR_ANCHORS)
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\u2028", "\n")
        .replace("\u2029", "\n")
    )
    # Some providers expose an empty paragraph as a single control or joiner.
    # Preserve joiners (and indentation) in real prose.
    markers = "\x00\u200c\u200d\u00ad"
    if any(marker in normalized for marker in markers):
        normalized = "\n".join(
            "".join(c for c in line if c not in markers)
            if all(c.isspace() or c in markers for c in line)
            else line
            for line in normalized.split("\n")
        )
    return normalized


def boundary_kind(text: str, *, before: bool) -> str:
    text = visible_context(text)
    if not text:
        return "empty"
    char = text[-1] if before else text[0]
    if char == "\n":
        return "newline"
    if char.isspace():
        return "space"
    if char in ".!?":
        return "sentence"
    if char in "([{":
        return "opening"
    if char in ')]}"\u201d\u2019':
        return "closing"
    if char.isalnum():
        return "word"
    if char in ",;:/-":
        return "punctuation"
    return "other"


def initial_case(text: str) -> str:
    text = text.lstrip()
    if not text:
        return "empty"
    return "upper" if text[0].isupper() else ("lower" if text[0].islower() else "other")


def last_word(text: str) -> str:
    words = text.split()
    return words[-1].rstrip('"\u201d\u2019)]}') if words else ""


def protected_terminal(text: str) -> bool:
    word = last_word(text)
    return (
        text.endswith("..")
        or word.lower() in ABBREVIATIONS
        or bool(word != "I." and re.fullmatch(r"(?:[A-Za-z]\.)+", word))
    )


def capitalized_word(word: str) -> bool:
    normalized = word.replace("\u2019", "'")
    return bool(
        normalized
        and normalized != "I"
        and not normalized.startswith("I'")
        and normalized[0].isupper()
        and normalized[1:].islower()
    )


# Only unambiguous common opening words are lowered. Unknown words may be names.
COMMON_OPENERS = frozenset(
    [
        "a",
        "an",
        "the",
        "this",
        "that",
        "these",
        "those",
        "it",
        "its",
        "we",
        "you",
        "he",
        "she",
        "they",
        "them",
        "our",
        "your",
        "their",
        "my",
        "his",
        "her",
        "and",
        "or",
        "but",
        "so",
        "because",
        "although",
        "though",
        "while",
        "when",
        "where",
        "which",
        "who",
        "what",
        "how",
        "why",
        "if",
        "unless",
        "until",
        "since",
        "for",
        "from",
        "with",
        "without",
        "into",
        "onto",
        "to",
        "of",
        "at",
        "by",
        "on",
        "in",
        "as",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "do",
        "does",
        "did",
        "have",
        "has",
        "had",
        "can",
        "could",
        "would",
        "should",
        "might",
        "must",
        "not",
        "no",
        "yes",
        "just",
        "also",
        "even",
        "really",
        "very",
        "quite",
        "some",
        "any",
        "all",
        "each",
        "every",
        "another",
        "other",
        "more",
        "most",
        "less",
        "much",
        "many",
        "few",
        "first",
        "then",
        "than",
        "there",
        "here",
        "now",
        "perhaps",
        "probably",
        "actually",
        "basically",
        "please",
        "thanks",
        "thank",
        "well",
        "let",
        "lets",
        "instead",
        "only",
        "still",
        "already",
        "about",
        "around",
        "between",
        "both",
        "either",
        "neither",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
    ]
)


@dataclass(frozen=True)
class CaretContext:
    before: str
    after: str
    selected_lowercase_word: bool = False
    selected_trailing_space: bool = False
    selected_leading_space: bool = False


@dataclass(frozen=True)
class InsertionPlan:
    style: str
    label: str
    context: CaretContext | None = None
    trim_terminal: bool = True
    reason: str = "explicit"
    automatic: bool = False
    casual: bool = False


def choose_plan(mode: str, context: CaretContext | None, *, bullet=False) -> InsertionPlan:
    if mode == "casual":
        base = choose_plan("auto", context, bullet=bullet)
        return replace(base, label="Casual bullets" if bullet else "Casual", casual=True)
    if bullet:
        return InsertionPlan("standalone", "Bullets", reason="bullet")
    if mode == "standalone":
        return InsertionPlan("standalone", "Standalone")
    if mode == "insert":
        return InsertionPlan("insert", "Insert", context)
    if context is None:
        return InsertionPlan("standalone", "Auto: unavailable", reason="no_context", automatic=True)
    # A newline is a paragraph boundary even after trailing indentation.
    line = visible_context(context.before).rsplit("\n", 1)[-1].rstrip()
    start = not line or bool(re.search(r"[.!?][\"'\u201d\u2019)\]}]*$", line))
    start = start or bool(
        re.fullmatch(r"[\s(\[{\"\u201c\u2018]*|(?:[-*\u2022]|\d+[.)])\s*", line.lstrip())
    )
    if last_word(line).lower() in CONTINUING_ABBREVIATIONS:
        start = False
    return InsertionPlan(
        "standalone" if start else "insert",
        "Auto: standalone" if start else "Auto: insert",
        context,
        trim_terminal=bool(visible_context(context.after).split("\n", 1)[0].strip()),
        reason="empty_paragraph"
        if not line
        else (
            "boundary"
            if start
            else ("word_replacement" if context.selected_lowercase_word else "continuation")
        ),
        automatic=True,
    )


def format_insertion(text: str, plan: InsertionPlan, standalone: str) -> str:
    if plan.casual:
        prepared = format_insertion(text, replace(plan, casual=False), standalone)
        # Keep internal dots (3.14, example.com); drop sentence-final dots,
        # including those just before closing quotes or the configured suffix.
        return re.sub(r"""\.+(?=[)"'\u2019\u201d\]}]*(?:\s|$))""", "", prepared.lower())
    if not text.strip():
        return ""
    if plan.style == "standalone":
        cleaned = standalone.rstrip()
    else:
        cleaned = text.strip()
        opening = closing = ""
        quotes = {'"': '"', "'": "'", "\u201c": "\u201d", "\u2018": "\u2019"}
        if len(cleaned) > 2 and quotes.get(cleaned[0]) == cleaned[-1]:
            opening, cleaned, closing = cleaned[0], cleaned[1:-1], cleaned[-1]
        continuation = plan.trim_terminal
        # Remove a provider's sentence-ending punctuation, preserving ellipses,
        # decimals, initials, and abbreviations that have meaningful final dots.
        # At the end of existing text, keep punctuation to finish the sentence.
        if continuation and cleaned.endswith(("!", "?")):
            cleaned = cleaned.rstrip("!?")
        elif continuation and cleaned.endswith(".") and not protected_terminal(cleaned):
            cleaned = cleaned[:-1]
        match = re.match(r"(\w+)(.*)", cleaned, re.DOTALL)
        replacement_start = re.match(r"([^\W\d_]+(?:['\u2019-][^\W\d_]+)*)(.*)", cleaned, re.DOTALL)
        if match and match[1].istitle() and match[1].lower() in COMMON_OPENERS:
            cleaned = match[1].lower() + match[2]
        elif (
            plan.context is not None
            and plan.context.selected_lowercase_word
            and replacement_start is not None
            and capitalized_word(replacement_start[1])
        ):
            # Replacing an explicitly lowercase word supplies a stronger case
            # signal than a provider's default sentence-initial capitalization.
            cleaned = replacement_start[1].lower() + replacement_start[2]
        cleaned = opening + cleaned + closing
    context = plan.context
    if context is None:
        return cleaned if plan.style == "insert" else standalone
    before, after = visible_context(context.before), visible_context(context.after)
    # An existing full stop can supply the final dot of an abbreviation.
    if (
        after.startswith(".")
        and not after.startswith("..")
        and cleaned.endswith(".")
        and not cleaned.endswith("..")
        and protected_terminal(cleaned)
    ):
        cleaned = cleaned[:-1]
    # Avoid duplicate punctuation at a splice, including standalone inserts.
    if (
        after[:1] in (".", "!", "?", ",", ";", ":")
        and cleaned.endswith(tuple(".!?,;:"))
        and not protected_terminal(cleaned)
    ):
        cleaned = cleaned.rstrip(".!?,;:")
    leading = ""
    trailing = ""
    word_splice = bool(before and after and before[-1].isalnum() and after[0].isalnum())
    if (
        (
            before
            and (not word_splice or context.selected_leading_space)
            and not before[-1].isspace()
            and before[-1] not in "([{\u201c\u2018/\u2014-"
            and (before[-1] != '"' or bool(re.search(r'[^\s(\[{\u2014]"$', before)))
        )
        and cleaned
        and (
            cleaned[0] not in ',.;:!?)]}"\u201d\u2019'
            or (len(cleaned) > 2 and cleaned.startswith('"') and cleaned.endswith('"'))
        )
    ):
        leading = " "
    if after:
        if (
            (not word_splice or context.selected_trailing_space)
            and not after[0].isspace()
            and after[0] not in ',.;:!?)]}"\u201d\u2019/\u2014-'
        ):
            trailing = " "
    elif plan.style == "standalone":
        # Retain the configured suffix at the end of a paragraph/document.
        trailing = standalone[len(standalone.rstrip()) :]
    elif context.selected_trailing_space:
        trailing = " "
    # Rich editors may expose a virtual final newline. It cannot substitute
    # for the requested output suffix; retain that suffix for the next
    # dictation even if its accessibility read later falls back.
    paragraph_end = not after or (after.startswith("\n") and not after.strip())
    if paragraph_end and (plan.automatic or plan.style == "standalone"):
        suffix = standalone[len(standalone.rstrip()) :]
        if suffix == " " or (suffix == "\n" and not after):
            trailing = suffix
    return leading + cleaned + trailing
