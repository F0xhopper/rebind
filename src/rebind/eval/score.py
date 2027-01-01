"""Scoring a finished book against a transcription somebody else made, such as Wikisource's.

The transcription has errors too, so every difference is listed for a look at the scan rather than only counted.
"""

from __future__ import annotations

import difflib
import re
import zipfile
from pathlib import Path
from typing import Any

from lxml import etree, html

from ..text import key

EPUB = "{http://www.idpf.org/2007/ops}type"
PUNCT = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "—"})


def epub_paragraphs(path: Path) -> list[dict]:
    """Every block of a book in reading order: {'kind', 'text'}."""
    out = []
    with zipfile.ZipFile(path) as z:
        opf: Any = etree.fromstring(z.read("EPUB/package.opf"))
        ns = {"o": "http://www.idpf.org/2007/opf"}
        hrefs = {i.get("id"): i.get("href") for i in opf.iterfind(".//o:item", ns)}
        for ref in opf.iterfind(".//o:itemref", ns):
            href = hrefs[ref.get("idref")]
            if not re.match(r"s\d+\.xhtml", href):
                continue
            root: Any = etree.fromstring(z.read(f"EPUB/{href}"))
            for el in root.iter("{*}p", "{*}h2", "{*}h3", "{*}h4"):
                for a in el.iter("{*}a"):
                    if a.get(EPUB) == "noteref" or a.get("class") == "backlink":
                        a.text = ""
                tag = etree.QName(el).localname
                note = any(etree.QName(x).localname == "aside" for x in el.iterancestors())
                lines = el.findall("{*}span[@class]")
                text = (
                    " ".join("".join(x.itertext()) for x in lines)
                    if any("line" in x.get("class", "") for x in lines)
                    else "".join(el.itertext())
                )
                kind = "note" if note else "heading" if tag != "p" or el.get("class") == "number" else "p"
                out.append({"kind": kind, "text": " ".join(text.split())})
    return [x for x in out if x["text"]]


def html_paragraphs(page: bytes) -> list[dict]:
    """The same from a Wikisource page's rendered HTML."""
    root: Any = html.fromstring(page)
    for bad in root.xpath(
        "//*[contains(@class,'reference') or contains(@class,'pagenum') or contains(@class,'ws-noexport') or contains(@class,'mw-editsection')"
        " or contains(@class,'wst-header') or contains(@class,'licence') or contains(@id,'headertemplate')]|//style|//script"
    ):
        bad.drop_tree()
    for br in root.iter("br"):
        br.tail = " " + (br.tail or "")
    return [{"kind": "p", "text": t} for p in root.iter("p") if (t := " ".join(p.text_content().replace("\u200b", "").split()))]


def words_of(paras: list[dict]) -> list[str]:
    return [w for p in paras for w in re.sub(r"[—–]", " — ", p["text"]).split() if key(w)]


def compare(ours: list[dict], theirs: list[dict]) -> dict:
    """Word, punctuation and paragraph differences."""
    a, b = words_of(ours), words_of(theirs)
    # one side may write 'to-day' and the other 'today'
    ka, kb = [key(w).replace("-", "") for w in a], [key(w).replace("-", "") for w in b]
    diffs, wrong, punct, same, hyphen = [], 0, [], 0, 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ka, kb, autojunk=False).get_opcodes():
        if op == "equal":
            for x, y in zip(a[i1:i2], b[j1:j2], strict=True):
                same += 1
                hyphen += key(x) != key(y)
                if x.translate(PUNCT) != y.translate(PUNCT) and key(x) == key(y):
                    punct.append((x, y))
        elif "".join(ka[i1:i2]) != "".join(kb[j1:j2]):
            wrong += max(i2 - i1, j2 - j1)
            diffs.append({"before": " ".join(a[max(0, i1 - 4) : i1]), "ours": " ".join(a[i1:i2]), "theirs": " ".join(b[j1:j2])})
    return {
        "words": len(b),
        "wrong_words": wrong,
        "word_error": round(wrong / max(1, len(b)), 6),
        "differences": diffs,
        "hyphen_differences": hyphen,
        "punctuation_differences": len(punct),
        "punctuation": punct[:200],
        "paragraphs": breaks(ours, theirs),
    }


def breaks(ours: list[dict], theirs: list[dict]) -> dict:
    """Paragraph starts found, missed and made up, judged by the words around each start."""

    def starts(paras: list[dict]) -> set[tuple]:
        ps = [[key(w) for w in p["text"].split() if key(w)] for p in paras if p["kind"] == "p"]
        return {tuple(x[-3:]) + ("|",) + tuple(y[:3]) for x, y in zip(ps, ps[1:], strict=False) if x and y}

    mine, real = starts(ours), starts(theirs)
    return {
        "found": len(mine & real),
        "missed": [" ".join(x) for x in sorted(real - mine)],
        "extra": [" ".join(x) for x in sorted(mine - real)],
    }
