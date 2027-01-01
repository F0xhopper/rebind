"""Turning printed tokens into typeset text: quotes, spaces, dashes, ligatures. Words are not touched here."""

from __future__ import annotations

import re
import unicodedata

from ..text import is_number

LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st", "ƈ": "c"})
ELISIONS = {
    "tis",
    "twas",
    "twere",
    "twill",
    "twould",
    "em",
    "gainst",
    "neath",
    "twixt",
    "midst",
    "bout",
    "cause",
    "til",
    "tisn't",
    "twasn't",
}
CLOSERS = re.compile(r"^[;:!?,.)\]”’»]+$")


def clean(word: str, long_s: str) -> str:
    word = unicodedata.normalize("NFC", word.translate(LIGATURES)).replace("\u00ad", "")
    word = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", word)
    word = re.sub(r"^,,(?=$|\w)", "„", word)  # ditto marks read as two commas
    if long_s != "keep":
        word = word.replace("ſ", "s")
    return re.sub(r"-{2,}", "—", word).replace("...", "…")


def typeset(tokens: list[dict], long_s: str = "modern") -> list[dict]:
    """Tokens of one paragraph with spacing decided: each gets 'sp', whether a space comes before it."""
    out: list[dict] = []
    glue = True  # nothing before the first word
    open_double = False
    for t in tokens:
        if "t" not in t:
            out.append(t)
            glue = glue or "br" in t
            continue
        w = clean(t["t"], long_s)
        if not w:
            continue
        if w in ('"', "“", "”"):
            w = "”" if open_double else "“"
        w, open_double = curl(w, open_double)
        space = not glue
        glue = False
        if CLOSERS.match(w) and not w.startswith("…") and out:
            space = False
        if re.fullmatch(r"[“‘(\[«]+", w):
            glue = True
        if re.fullmatch(r"—+", w):
            space, glue = False, True
        elif w.startswith("—") and len(w) > 1 and out:
            space = False
        elif w.endswith("—") and len(w) > 1:
            glue = True
        # old type set a space before these, inside one chunk as well as between two
        w = re.sub(r"\s+([;:!?])", r"\1", w)
        out.append({**t, "t": w, "sp": space})
    closes = 0  # an opening single quote that nothing closes is an apostrophe: 'till, 'stablishment
    for t in reversed(out):
        w = t.get("t", "")
        if re.fullmatch(r"[“(\[]*‘[\w-]+[.,;:!?]*’[”.,;:!?…)\]—]*", w):
            continue  # one word in quotation marks of its own: ‘form’
        if re.match(r"‘[a-zæœ]", w):
            if closes:
                closes -= 1
            else:
                w = t["t"] = "’" + w[1:]
        closes += bool(re.search(r"[\w.,;:!?…]’[”.,;:!?)]*(?:—|$)", w)) and not re.search(r"s’$|th’$|o’$", w)
    return upright_brackets(out)


def upright_brackets(tokens: list[dict]) -> list[dict]:
    """A bracket that opens in italics and closes in upright type, or the other way about, is upright at both ends."""
    words = [i for i, t in enumerate(tokens) if "t" in t]
    lone: set[int] = set()
    opened: list[int] = []
    for i in words:
        w = tokens[i]["t"]
        if w.startswith("(") and ")" not in w:
            opened.append(i)
        elif ")" in w and "(" not in w and opened:
            j = opened.pop()
            if bool(tokens[i].get("i")) != bool(tokens[j].get("i")):
                lone.add(j if tokens[j].get("i") else i)
    out: list[dict] = []
    for i, t in enumerate(tokens):
        w = t.get("t", "")
        if i in lone and w.startswith("(") and len(w) > 1:
            out += [{**t, "t": "(", "i": False}, {**t, "t": w[1:], "sp": False}]
        elif i in lone and w.find(")") > 0:
            at = w.find(")")
            out += [{**t, "t": w[:at]}, {**t, "t": w[at:], "i": False, "sp": False}]
        else:
            out.append(t)
    return out


def curl(w: str, is_open: bool) -> tuple[str, bool]:
    chars = list(w)
    for i, c in enumerate(chars):
        before = "".join(chars[:i])
        starts = not re.search(r"[\w.,;:!?…)]", before) or before.endswith(("—", "("))
        if c in '"“”':
            opening = c == "“" or (c == '"' and starts and not (is_open and i == len(chars) - 1 and i > 0))
            if c == "”":
                opening = False
            chars[i], is_open = ("“", True) if opening else ("”", False)
        elif c == "'":
            rest = "".join(chars[i + 1 :]).strip('.,;:!?"”').lower()
            opening = starts and rest not in ELISIONS and not re.match(r"\d\ds?$", rest) and bool(rest)
            chars[i] = "‘" if opening else "’"
        elif c == "‘" and "".join(chars[i + 1 :]).strip('.,;:!?"”').lower() in ELISIONS:
            chars[i] = "’"
    return "".join(chars), is_open


SMALL = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "but",
    "nor",
    "of",
    "to",
    "in",
    "on",
    "at",
    "by",
    "for",
    "from",
    "with",
    "as",
    "into",
    "de",
    "du",
    "la",
    "le",
    "et",
    "der",
    "von",
    "upon",
    "is",
}


def title_case(text: str, vocab: dict[str, dict[str, int]] | None = None) -> str:
    """Capitals set for show, put back to ordinary title case. Roman numerals and initials stay."""
    words = re.sub(r"—(?=\S)", "—\0 ", text).split(" ")  # a word after a dash is a word of its own
    words = [w for w in words if w]
    out: list[str] = []
    for i, w in enumerate(words):
        bare = re.sub(r"[^\w]", "", w)
        if (
            not bare.isupper()
            or re.fullmatch(r"(?=[IVXLCM])M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", bare)
            and len(bare) > 1
            or re.fullmatch(r"(\w\.)+[,;:]?", w)
            or re.fullmatch(r"\d+[A-Z]", bare)
        ):
            out.append(w)
            continue
        low = w.lower()
        first = (
            i == 0
            or i == len(words) - 1
            or out[-1].endswith((":", "—", "—\0", ".", "“"))
            or all(is_number(x.strip(" .:")) for x in out)
        )
        out.append(low if low.strip(".,;:") in SMALL and not first else "-".join(capital(p) for p in low.split("-")))
    return " ".join(out).replace("—\0 ", "—")


def capital(w: str) -> str:
    m = re.search(r"\w", w)
    return w[: m.start()] + w[m.start()].upper() + w[m.start() + 1 :] if m else w
