from __future__ import annotations

import re

_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                         "–": "-", "—": "-", " ": " ", " ": " "})


def norm(s: str) -> str:
    s = s.translate(_QUOTES).lower()
    s = re.sub(r"(?<=\d)[,  ](?=\d{3}\b)", "", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _pattern(form: str) -> re.Pattern:
    f = norm(form)
    left = r"(?<![\w])" if f[:1].isalnum() else ""
    right = r"(?![\w])" if f[-1:].isalnum() else ""
    return re.compile(left + re.escape(f) + right)


def contains(text: str, forms) -> bool:
    """True if any surface form occurs in text as a whole token sequence."""
    if not forms:
        return False
    if isinstance(forms, str):
        forms = [forms]
    t = norm(text)
    return any(f and _pattern(f).search(t) for f in forms)


def find_positions(text: str, form: str) -> list[int]:
    """Character offsets (in the normalised text) of every occurrence."""
    return [m.start() for m in _pattern(form).finditer(norm(text))]


def fact_forms(fact: dict) -> list[str]:
    return [fact["key"]] + [a for a in fact.get("alt_keys") or [] if a]


def replace_value(text: str, old: str, new: str) -> tuple[str, int]:
    """Replace every occurrence of `old` (case-insensitive, whole-token) with `new`
    in the original (un-normalised) text. Returns (new_text, n_replacements)."""
    left = r"(?<![\w])" if old[:1].isalnum() else ""
    right = r"(?![\w])" if old[-1:].isalnum() else ""
    pat = re.compile(left + re.escape(old) + right, flags=re.IGNORECASE)
    return pat.subn(lambda m: new, text)
