"""Words: how two readings are compared, and how a line from the first reader is taken apart."""

from __future__ import annotations

import functools
import re
import unicodedata
from pathlib import Path

EDGE = ".,;:!?()[]{}\"'*-_/\\|^~<>«»·•¬\u00ad§†‡"
_FOLD = str.maketrans(
    {"’": "'", "‘": "'", "“": '"', "”": '"', "—": "-", "–": "-", "æ": "ae", "œ": "oe", "Æ": "AE", "Œ": "OE", "ſ": "s"}
)
SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
SIGNS = "*†‡§‖¶"


def key(word: str) -> str:
    """What two readings must share to agree: letters and figures, whatever the quotes, case, ligatures or kind of s."""
    return unicodedata.normalize("NFKC", word.translate(_FOLD)).strip(EDGE).lower()


def letters(words: list[str]) -> str:
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", "".join(words).translate(_FOLD))).lower()


def parse_line(line: str) -> list[dict]:
    """A line of the first reading as tokens: {'t': text, 'i': italic} for words, {'ref': mark} for footnote marks."""
    line = unicodedata.normalize("NFC", line).strip()
    line = re.sub(r"([⁰¹²³⁴⁵⁶⁷⁸⁹]+)", lambda m: "^" + m.group(1).translate(SUPERSCRIPT), line)
    line = re.sub(r"(?<![\w*])\*(?=[^\W\d_])([^*]*[^\s*])\*(?![\w*])", r"_\1_", line)  # *Life,* is another way to write _Life,_
    line = line.replace("||", "‖")
    line = re.sub(rf"(?<=\w)\s+([{SIGNS}]{{1,3}})(?=[.,;:!?)])", r"\1", line)  # 'and Irenæus ‖), says'
    line = re.sub(r"(?<=[^\s_])—_(?=[^\s_])", "— _", line)  # 'Question II.—_What is meant_': the italics begin after the dash
    out: list[dict] = []
    italic = False
    line = re.sub(r"(\S)\^(\d{1,2})—(?=\S)", r"\1^\2 —", line)  # a mark before a dash
    for chunk in line.split():
        # an underscore opens or closes italics only at the edge of a word
        m = re.match(r"^([^\w_]*)_(?=\S)(.*)$", chunk) if not italic else None
        if m:
            italic, chunk = True, m.group(1) + m.group(2)
        closes = False
        if italic and "_" in chunk:
            chunk, closes = chunk.replace("_", "", 1), True
        chunk = chunk.replace("_", "") if re.search(r"\w_|_\w", chunk) else chunk
        lead = re.match(r"^\^\{?(\d{1,3}|[a-z*†‡§])\}?(?=[“\"‘'(]?[^\W\d_a-z])(.+)$", chunk)
        if lead:  # a note mark in front of the first word of a paragraph
            out.append({"ref": lead.group(1)})
            chunk = lead.group(2)
        m = re.match(rf"^(.*?)\^\{{?(\d{{1,3}}|[a-z*†‡§])\}}?([{re.escape('.,;:!?”’)—-' + chr(34) + chr(39))}]*)$", chunk)
        sign = re.match(rf"^(.*?[\w.,;:!?”’)\"'])([{SIGNS}]{{1,3}})([.,;:!?”’)]*)$", chunk) if not m else None
        if m:
            word = m.group(1) + m.group(3)
            if word:
                out.append({"t": word, "i": italic})
            out.append({"ref": m.group(2)})
        elif sign:
            out += [{"t": sign.group(1) + sign.group(3), "i": italic}, {"ref": sign.group(2)}]
        elif re.fullmatch(rf"[{SIGNS}]{{1,3}}", chunk) and chunk != "—":
            out.append({"ref": chunk})
        elif chunk:
            out.append({"t": chunk, "i": italic})
        if closes:
            italic = False
    return out


def carry_italics(lines: list[str]) -> list[str]:
    """Italics opened on one line and closed on the next, marked on each line by itself."""
    out = list(lines)
    opens, closes = re.compile(r"(?:^|(?<=[\s(\[\"“‘'—]))_(?=[^\s_])"), re.compile(r"(?<=[^\s_])_(?=$|[\W\d])")
    for i in range(len(out) - 1):
        a, b = out[i], out[i + 1]
        last = max((m.start() for m in opens.finditer(a)), default=-1)
        if last < 0 or closes.search(a, last + 1):
            continue
        shut, fresh = closes.search(b), opens.search(b)
        if shut and not (fresh and fresh.start() < shut.start()):
            out[i], out[i + 1] = a.rstrip() + "_", "_" + b.lstrip()
    return out


def plain(tokens: list[dict]) -> str:
    return " ".join(t["t"] for t in tokens if "t" in t)


ROMAN = re.compile(r"^(?=[mdclxvi])m{0,3}(cm|cd|d?c{0,4})(xc|xl|l?x{0,4})(ix|iv|v?i{0,4})$", re.I)


def is_number(word: str) -> bool:
    w = word.strip(EDGE + " ")
    return bool(re.fullmatch(r"\d{1,4}", w) or (w and ROMAN.match(w)))


def roman_value(word: str) -> int:
    values, total = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}, 0
    w = word.lower()
    for a, b in zip(w, [*w[1:], ""], strict=True):
        total += -values[a] if b and values[b] > values[a] else values[a]
    return total


@functools.cache
def word_list() -> frozenset[str]:
    p = Path("/usr/share/dict/words")
    return frozenset(p.read_text(encoding="utf-8", errors="replace").lower().split()) if p.exists() else frozenset()


@functools.cache
def names() -> frozenset[str]:
    """Words the word list has only with a capital: Thomas, Paris."""
    p = Path("/usr/share/dict/words")
    words = set(p.read_text(encoding="utf-8", errors="replace").split()) if p.exists() else set()
    return frozenset(w.lower() for w in words if w[:1].isupper() and w.lower() not in words)


def is_name(word: str) -> bool:
    """Whether a word printed all in capitals is most likely a name: the list has it only as one, or not at all."""
    w = word.lower()
    return bool(word_list()) and w.isalpha() and len(w) > 3 and (w in names() or not known(w))


def known(word: str) -> bool:
    words = word_list()
    if word in words:
        return True
    return any(
        word.endswith(a) and word[: -len(a)] + b in words
        for a, b in (
            ("s", ""),
            ("es", ""),
            ("ies", "y"),
            ("ied", "y"),
            ("men", "man"),
            ("ed", ""),
            ("ed", "e"),
            ("ing", ""),
            ("ing", "e"),
            ("ly", ""),
            ("ise", "ize"),
            ("ised", "ize"),
            ("ising", "ize"),
            ("isation", "ization"),
            ("isations", "ization"),
            ("our", "or"),
            ("oured", "or"),
            ("d", ""),
            ("er", ""),
            ("est", ""),
            ("ness", ""),
            ("able", ""),
            ("able", "e"),
            ("ally", "al"),
            ("lled", "l"),
            ("lling", "l"),
        )
        if len(word) > len(a) + 2
    )
