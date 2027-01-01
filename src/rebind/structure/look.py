"""What each part of a page is, seen on the page. A model is shown the scan and the lines already read, by number, and says
which run of lines is what. It returns numbers and kinds only, so it cannot change a word."""

from __future__ import annotations

import concurrent.futures as cf
import json
from typing import Any

from ..book import Book, digest
from ..context import Context
from ..engines import claude
from .measure import Line
from .passages import CARRIES_ON, REMOVED

SEEN = "seen on the page"
UNCHECKED = "a rule, unchecked"
MANY = 5  # headings on one page; more than this is a list of them
SIDE = "two lists side by side"
HEADS = ("chapter_heading", "section_heading", "sub_heading")

KINDS = {
    "paragraph": "ordinary text. One block for each paragraph",
    "chapter_heading": "the number and the title of a chapter or a part as large (preface, appendix), number, title and subtitle together in one block",
    "section_heading": "a heading inside a chapter, all its lines in one block",
    "summary": "a few lines under a chapter title that say what the chapter is about",
    "quote": "prose set apart from the text by a deeper margin or smaller type. Quotation marks alone do not make it one",
    "verse": "poetry, a hymn or a song, where the poet ends the lines. One block for each stanza. Prose in a narrow column is paragraph",
    "list": "entries one under another, such as names, dates or amounts, or a page of contents. A new block for every entry, however many there are; only an entry that runs over several lines has more than one line",
    "table": "rows and columns that make sense only side by side. One block for the whole table",
    "attribution": "the name, place or date that signs a letter, preface or quotation",
    "caption": "words that belong to a picture",
    "note": "a note at the foot of the page. One block for each note",
    "furniture": "not part of the book's text: running head, page number, printer's mark, catchword, ornament, library stamp",
}
PROMPT = (
    "This is a page of a printed book. Its lines have been read already and are listed below by number, with the first words of "
    "each. Look at the page and divide the lines into blocks. Every line belongs to exactly one block, and blocks are listed in "
    "the order of the line numbers.\n\nKinds:\n{kinds}\n\n"
    "For each block give: first and last, its line numbers; kind; and continues, true only for the first paragraph, quote, "
    "stanza, list entry or note on the page if it carries on from the page before.\n"
    "A new paragraph shows by its indent, or by a short line before it. A large first letter sets lines in without beginning a "
    "new paragraph. Judge by what you see on the page, not by what the words lead you to expect.\n\nLines:\n{lines}"
)


def ask(ctx: Context, n: int, lines: list[Line], model: str = claude.HAIKU, effort: str = "high") -> list[dict[str, Any]]:
    rows = "\n".join(f"{i} {ln.text[:48]}" for i, ln in enumerate(lines, 1))
    kinds = "\n".join(f"{k}: {v}" for k, v in KINDS.items())
    block = {
        "type": "object",
        "properties": {
            "first": {"type": "integer"},
            "last": {"type": "integer"},
            "kind": {"type": "string", "enum": list(KINDS)},
            "continues": {"type": "boolean"},
        },
        "required": ["first", "last", "kind", "continues"],
        "additionalProperties": False,
    }
    r = claude.ask(
        ctx,
        model,
        [claude.page_image(ctx.book.image(n)), {"type": "text", "text": PROMPT.format(kinds=kinds, lines=rows)}],
        f"look at page {n}",
        max_tokens=16000,
        effort=effort,
        hold=0.01 if model == claude.HAIKU else 0.05,
        fmt=claude.schema({"blocks": {"type": "array", "items": block}}),
    )
    try:
        blocks = json.loads(r.text)["blocks"] if r.whole else []
    except (json.JSONDecodeError, KeyError):
        return []
    return blocks if whole(blocks, len(lines)) else []


def whole(blocks: list[dict], count: int) -> bool:
    """Every line in one block, in order."""
    at = 0
    for b in blocks:
        if b["first"] != at + 1 or b["last"] < b["first"]:
            return False
        at = b["last"]
    return at == count


def over(book: Book, ctx: Context, pages: dict[int, list[Line]]) -> None:
    """Look at every page once, and put what was seen together with what the rules found."""
    saved = book.read_json("decisions", "look.json", default={}) or {}
    keys = {n: digest("look", 2, [ln.text for ln in lines]) for n, lines in pages.items() if lines}
    todo = [] if ctx.free else [n for n, k in keys.items() if saved.get(str(n), {}).get("key") != k]

    def one(n: int) -> tuple[int, list[dict]]:
        ctx.check_cancelled()
        return n, ask(ctx, n, pages[n]) or ask(ctx, n, pages[n])

    with cf.ThreadPoolExecutor(10) as pool:
        for i, (n, blocks) in enumerate(pool.map(one, todo)):
            saved[str(n)] = {"key": keys[n], "blocks": blocks}
            book.write_json(saved, "decisions", "look.json")
            ctx.progress("label", i + 1, len(todo))
    for n, k in keys.items():
        here = saved.get(str(n), {})
        if here.get("key") == k and here["blocks"]:
            merge(pages[n], here["blocks"])


def merge(lines: list[Line], blocks: list[dict]) -> None:
    """What the page shows decides between text, heading, verse and list. The rules, which know the whole book, keep the running
    heads, the page numbers, the notes, and how the top of a page follows the page before."""
    seen = [""] * len(lines)
    entries = [b["last"] - b["first"] + 1 for b in blocks if b["kind"] == "list"]
    prose = len(entries) == 1 or sum(entries) > 4 * len(entries)  # one alone, or long ones: numbered remarks, and not a list
    listed = not entries and sum(b["kind"] in HEADS for b in blocks) > MANY
    paired = any(ln.why == SIDE for ln in lines)
    for b in blocks:
        part = lines[b["first"] - 1 : b["last"]]
        kind = b["kind"]
        if kind == "verse" and sum(ln.text.lstrip("\"'“‘([*_—-")[:1].isupper() for ln in part) < 0.6 * len(part):
            kind = ""  # a poet's lines begin with capitals; these may be prose in a narrow column, so the rules decide
        if kind == "list" and prose:
            kind = "paragraph"
        if kind == "attribution" and any(max(ln.indent, ln.short) < 2 for ln in part):
            kind = ""  # full lines do not sign anything
        if kind in HEADS and not any(ln.centred or ln.bold or ln.caps or min(ln.indent, ln.short) > 1 for ln in part):
            kind = ""
        if kind == "section_heading" and entries and not prose:
            kind = "sub_heading"  # a line that parts a list
        for i, ln in enumerate(part):
            seen[b["first"] - 1 + i] = kind
            ln.starts = i == 0
    for a, b in regions(lines, seen):  # a list or a table is one thing: all of it text, or all of it a picture
        part = lines[a:b]
        drawn = paired or seen[a:b].count("table") > 0.5 * len(part)
        for ln in part:
            ln.label = "table" if drawn else "entry"
            ln.why = SEEN if drawn or ln.starts else CARRIES_ON
    above = ""
    for i, (ln, kind) in enumerate(zip(lines, seen, strict=True)):
        if ln.label in REMOVED or ln.label in ("footnote", "margin", "ending"):
            continue
        if kind not in ("list", "table") and not (listed and kind in HEADS):
            alone = ln.starts and (i + 1 == len(lines) or bool(lines[i + 1].starts))
            said = decide(ln, kind, alone, above)
            if ln.label == "verse" and not ln.starts and i and lines[i - 1].short > 3 and kind == "paragraph":
                said = "verse"  # one line of a poem, quoted in the middle of a paragraph, after a line that stops short for it
            if said != ln.label or ln.why == UNCHECKED:
                ln.label, ln.why = said, SEEN
        if not above:
            ln.starts = None
        above = ln.label
    inscriptions(lines)


def inscriptions(lines: list[Line]) -> None:
    """A dedication, or the like: four lines or more, each set in the middle, which are neither a title nor verse."""
    run: list[Line] = []
    for ln in [*lines, None]:
        if (
            ln
            and ln.label in ("body", "quote", "heading_continued", *HEADS)
            and ln.why == SEEN
            and abs(ln.indent - ln.short) < 1.5
        ):
            run.append(ln)
            continue
        if len(run) > 3 and sum(x.indent > 2 for x in run) > 0.5 * len(run):
            for x in run:
                x.label = "inscription"
        run = []


def decide(ln: Line, kind: str, alone: bool | None, above: str) -> str:
    """One line outside the lists: what it is, from what was seen and what the rules had."""
    was, titled = ln.label, above in (*HEADS, "heading_continued")
    if kind in HEADS:
        if was in HEADS:
            return was
        return "heading_continued" if titled and (not ln.starts or was == "heading_continued") else kind
    if kind == "summary":
        return "heading_continued" if titled else was
    if kind in ("verse", "caption", "attribution"):
        return kind
    if kind == "paragraph":
        return was if was == "attribution" or was in HEADS and alone else "body"
    return "body" if was == "table" else was


def regions(lines: list[Line], seen: list[str]) -> list[tuple[int, int]]:
    """Runs of lines that are seen as a list or a table, in one column."""
    out: list[tuple[int, int]] = []
    for i, (ln, kind) in enumerate(zip(lines, seen, strict=True)):
        if kind not in ("list", "table") or ln.label in REMOVED or ln.label in ("footnote", "margin", *HEADS):
            continue
        if out and out[-1][1] == i and lines[i - 1].col == ln.col:
            out[-1] = (out[-1][0], i + 1)
        else:
            out.append((i, i + 1))
    return out
