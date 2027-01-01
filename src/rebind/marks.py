"""Note marks the reader missed. They are the smallest thing on the page, and a note without one cannot be reached.

Only pages whose notes and marks do not pair up are asked about, and the only question is which words each mark follows. The
answer is used if it gives a place for every note at the foot, in the same order, and each place is found in the page's text.
It can move a mark or put one in. It cannot touch a word, only
a closing quote that was the mark itself, misread.
"""

from __future__ import annotations

import json
import re
from typing import Any

from PIL import Image

from .book import Book, digest
from .context import Context
from .engines import claude
from .structure.measure import Line
from .text import letters

PROMPT = (
    "These two pictures are the upper and the lower part of one printed page, and overlap a little. At its foot are footnotes "
    "numbered or marked: {feet}. Each has a small raised mark in the text above. Find each mark in the text. For each one you "
    "can see, give: mark; before, the three printed words just before it, copied exactly; after, the word just after it, or "
    "empty. Do not guess from the sense: leave out a mark you cannot see."
)


def feet(lines: list[Line]) -> list[str]:
    return [x.tokens[0]["ref"] for x in lines if x.label == "footnote" and x.tokens and x.tokens[0].get("ref")]


def halves(ctx: Context, n: int) -> list[dict[str, Any]]:
    """The page in two parts, so that it is not made smaller."""
    out = []
    with Image.open(ctx.book.image(n)) as im:
        for top, bottom in ((0.0, 0.54), (0.46, 1.0)):
            part = im.convert("RGB").crop((0, int(top * im.height), im.width, int(bottom * im.height)))
            part.thumbnail((claude.LONG_SIDE, claude.LONG_SIDE), Image.Resampling.LANCZOS)
            out.append(claude.encode(part))
    return out


def ask(ctx: Context, n: int, want: list[str]) -> list[dict]:
    keys = ("mark", "before", "after")
    item = {"type": "object", "properties": {k: {"type": "string"} for k in keys}, "required": list(keys)}
    item["additionalProperties"] = False
    r = claude.ask(
        ctx,
        claude.SONNET,
        [*halves(ctx, n), {"type": "text", "text": PROMPT.format(feet=", ".join(want))}],
        f"marks page {n}",
        max_tokens=8000,
        effort="low",
        hold=0.05,
        fmt=claude.schema({"marks": {"type": "array", "items": item}}),
    )
    try:
        return json.loads(r.text)["marks"] if r.whole else []
    except (json.JSONDecodeError, KeyError):
        return []


def places(said: list[dict], lines: list[Line], want: list[str]) -> list[dict]:
    """Where each mark belongs, or nothing if the answer does not account for every note in order."""
    if [x["mark"].strip("^() .") for x in said] != want:
        return []
    words = [
        (letters([t["t"]]), t["box"]) for ln in lines if ln.label != "footnote" for t in ln.tokens if t.get("box") and t.get("t")
    ]
    words = [w for w in words if w[0]]
    out: list[dict] = []
    at = -1
    for x in said:
        before = [b for b in (letters([w]) for w in x["before"].split()) if b][-3:]
        after = letters([x["after"]])
        if not before:
            return []
        hits: list[int] = []
        for size in range(len(before), 0, -1):  # a word broken at the end of a line is in two pieces here
            tail = before[-size:]
            hits = [i for i in range(at + 1, len(words)) if i + 1 >= size and [w for w, _ in words[i + 1 - size : i + 1]] == tail]
            if len(hits) > 1 and after:
                hits = [i for i in hits if i + 1 < len(words) and words[i + 1][0] == after]
            if hits:
                break
        if len(hits) != 1:
            return []
        at = hits[0]
        quoted = x["before"].rstrip()[-1:] in "\"”’'"
        out.append({"mark": x["mark"].strip("^() ."), "box": words[at][1], "quoted": quoted})
    return out


def find(book: Book, ctx: Context, pages: dict[int, list[Line]], unpaired: set[int]) -> bool:
    """Ask about the pages whose notes and marks do not pair up. True if any page gained from it."""
    saved = book.read_json("proof", "marks.json", default={}) or {}
    gained = False
    for n in sorted(unpaired):
        lines = pages.get(n, [])
        want = feet(lines)
        ident = digest([want, [ln.text for ln in lines]])
        if not want or len(set(want)) != len(want) or saved.get(str(n), {}).get("key") == ident:
            continue
        ctx.check_cancelled()
        found = places(ask(ctx, n, want), lines, want)
        saved[str(n)] = {"key": ident, "marks": found}
        gained = gained or bool(found)
        book.write_json(saved, "proof", "marks.json")
    return gained


def put(lines: list[Line], marks: list[dict]) -> None:
    """Set the marks where they were found, in place of those the reader gave."""
    text = [ln for ln in lines if ln.label != "footnote"]
    spots = [next(((ln, t) for ln in text for t in ln.tokens if t.get("box") == m["box"]), None) for m in marks]
    if not marks or None in spots:
        return
    for ln in text:
        ln.tokens = [t for t in ln.tokens if "ref" not in t]
    for m, spot in zip(marks, spots, strict=True):
        if spot:
            ln, t = spot
            if re.fullmatch("1+", m["mark"]) and not m.get("quoted", True):  # a raised 11 that was read as a closing quote
                t["t"] = re.sub(r"(?<=[.,;:!?])[\"”]$", "", t["t"])
                if m["mark"] == "1":  # and a raised 1 as an apostrophe, but not in "the fathers'"
                    t["t"] = re.sub(r"(?<=[^\W\d_sS])['’]$", "", t["t"])
            ln.tokens.insert(next(i for i, x in enumerate(ln.tokens) if x is t) + 1, {"ref": m["mark"]})
