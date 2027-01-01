"""Stage 5: what each line is. Rules first; a model for the lines the rules leave open. It returns labels, never words."""

from __future__ import annotations

import collections
import concurrent.futures as cf
import re
import statistics
import threading
from collections.abc import Iterable
from dataclasses import dataclass

from rapidfuzz import fuzz

from ..book import Book, digest
from ..context import Context
from ..engines import claude
from ..read import NOT_READ, in_scope, is_old, offline
from ..text import EDGE, is_number, key, letters, roman_value
from . import pictures
from .measure import Line, book_shape, fill, find_gutter, load, set_columns, weigh

VERSION = 6
MODEL_LABELS = [
    "body",
    "chapter_heading",
    "section_heading",
    "sub_heading",
    "heading_continued",
    "quote",
    "verse",
    "epigraph",
    "attribution",
    "caption",
    "ornament",
    "printer_line",
    "running_head",
    "page_number",
    "signature_mark",
    "catchword",
    "footnote",
]
# lines whose words are not in the ebook as text: left out, shown as a picture, or made anew
NO_TEXT = {
    "running_head",
    "page_number",
    "signature_mark",
    "catchword",
    "table",
    "contents",
    "illustrations_list",
    "title",
    "imprint",
}
REMOVED = {"running_head", "page_number", "signature_mark", "catchword", "ornament", "printer_line"}
HEADING = re.compile(
    r"^(chapter|book|part|section|lecture|letter|canto|act|scene|sermon|essay|appendix|volume)\b\.?\s*"
    r"([ivxlcdm]+|\d+|the\s+\w+|one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|last)?\b\.?",
    re.I,
)
GROUP = 130


@dataclass
class Sorted:
    """Every line with what the rules alone say it is. Lines they leave open are still called 'body'."""

    scope: dict[int, dict]
    pages: dict[int, list[Line]]
    running: list[int]
    gutters: dict[int, float | None]
    drawn: dict[int, list[list[int]]]
    printed: dict[int, str]


def sort_lines(book: Book, texts: dict[int, dict]) -> Sorted:
    """The free part of labelling. Settling uses it too, so as not to pay for words that are left out of the book."""
    scope = {p["n"]: p for p in in_scope(book) if p["kind"] not in NOT_READ}
    pages = {n: load(t) for n, t in texts.items()}
    running = [n for n, p in scope.items() if p["kind"] == "text"]
    gutters = {n: find_gutter(best_boxes(book, n), scope[n]["width"]) for n in running}
    if sum(g is not None for g in gutters.values()) < 0.3 * len(running):  # one odd page does not make a book in columns
        gutters = dict.fromkeys(running)
    else:  # a column mostly taken up by pictures has few words, so look again where the other pages have their gutter
        usual = statistics.median(g / scope[n]["width"] for n, g in gutters.items() if g is not None)
        for n in running:
            if gutters[n] is None:
                g = find_gutter(best_boxes(book, n), scope[n]["width"], 0.04)
                gutters[n] = g if g is not None and abs(g / scope[n]["width"] - usual) < 0.05 else None
    for n in running:
        set_columns(pages[n], gutters[n])
        weigh(book.image(n), pages[n])
    drawn = {n: pictures.find(book.image(n), pages[n], shape_step(pages[n]), gutters[n]) for n in running}
    shape = book_shape({n: pages[n] for n in running} or pages)
    for n, lines in pages.items():
        fill(lines, shape, scope[n]["height"])

    for n, lines in pages.items():
        for ln in lines:
            if ln.margin:
                ln.label, ln.why = "margin", "the reader put it in the margin"
            elif scope[n]["kind"] in ("contents", "illustrations_list", "title", "imprint"):
                ln.label, ln.why = scope[n]["kind"], "the page is one"
    heads_and_numbers(pages, letters([book.details["title"]]))
    foot_marks(pages, is_old(book))
    if is_old(book):
        catchwords(pages)
    footnotes({n: pages[n] for n in running})
    tables({n: pages[n] for n in running})
    printed = printed_numbers(pages, [p["n"] for p in in_scope(book)])
    for n in running:
        captions(pages[n], drawn[n])
    entries({n: pages[n] for n in running})
    return Sorted(scope, pages, running, gutters, drawn, printed)


def label(book: Book, ctx: Context) -> None:
    texts = {p["n"]: book.read_json("text", f"{p['n']:04d}.json") for p in in_scope(book) if p["kind"] not in NOT_READ}
    s = sort_lines(book, texts)
    scope, pages, running, gutters, drawn, printed = s.scope, s.pages, s.running, s.gutters, s.drawn, s.printed
    asked = open_lines({n: pages[n] for n in running}) + [
        ln for n in scope if scope[n]["kind"] in ("dedication", "epigraph") for ln in pages[n] if ln.label == "body"
    ]
    if asked and not offline(book):
        ask_model(book, ctx, pages, scope, asked, printed)
    else:
        guess_all(pages, asked)
    below_notes({n: pages[n] for n in running}, is_old(book))
    for n, lines in pages.items():
        rows = [
            {
                "id": ln.id,
                "label": ln.label,
                "why": ln.why,
                "size": ln.size,
                "indent": ln.indent,
                "short": ln.short,
                "gap": ln.gap,
            }
            for ln in lines
        ]
        book.write_json(
            {"n": n, "printed": printed.get(n, ""), "lines": rows, "gutter": gutters.get(n), "pictures": drawn.get(n, [])},
            "labels",
            f"{n:04d}.json",
        )
    book.write_json({str(k): v for k, v in printed.items()}, "labels", "printed.json")
    ctx.progress("label", len(pages), len(pages))


def best_boxes(book: Book, n: int) -> dict:
    """The checking engine's reading that this page's boxes came from."""
    return book.reading("third", n) or book.reading("second", n) or {"lines": []}


def skeleton(ln: Line) -> str:
    """A line's letters without any page number at its ends."""
    words = ln.text.split()
    while words and is_number(words[0]) and len(words) > 1:
        words = words[1:]
    while words and re.search(r"\d", words[-1]) and len(words) > 1:
        words = words[:-1]
    return letters(words)


def heads_and_numbers(pages: dict[int, list[Line]], title: str = "") -> None:
    """Running heads repeat, in the same band of the page. Nothing is called one only because it is at the top."""
    tops = {n: next((ln for ln in lines if ln.label == "body"), None) for n, lines in pages.items()}
    tops = {n: ln for n, ln in tops.items() if ln and ln.at < 0.3 and not ln.guessed}
    bands = collections.Counter(
        round(ln.at / 0.02) for ln in tops.values() if ln.short > 0.5 or ln.caps or re.search(r"^\d|\d$", ln.text)
    )
    names = {n: skeleton(ln) for n, ln in tops.items()}
    for n, ln in tops.items():
        name = names[n]
        if is_number(ln.text) or len(name) < 3 or len(ln.text) > 90:
            continue
        alike = [
            m
            for m, other in names.items()
            if m != n and abs(m - n) <= 60 and abs(tops[m].at - ln.at) < 0.035 and fuzz.ratio(name, other) >= 84
        ]
        in_band = sum(bands[round(ln.at / 0.02) + d] for d in (-1, 0, 1)) >= max(4, 0.25 * len(tops))
        numbered = bool(re.match(r"^\W*\d{1,3}\b", ln.text) or re.search(r"\b\d{1,3}\W*$", ln.text))
        titled = numbered and ln.at < 0.15 and (fuzz.ratio(name, title) >= 84 or len(alike) >= 1)
        if titled or len(alike) >= 2 or (in_band and (len(alike) >= 1 or numbered) and ln.gap != 0 and len(ln.text) < 60):
            ln.label, ln.why = "running_head", f"repeats on {len(alike)} pages near this one"
            # a head split by the reader into two lines on one row
            for other in pages[n]:
                if other is not ln and other.label == "body" and other.at < ln.at + 0.012 and len(other.text) < 50:
                    other.label, other.why = "running_head", "on the same row as a running head"
    for lines in pages.values():
        live = [ln for ln in lines if ln.label == "body"]
        for ln in live[:2] + live[-2:]:
            if is_number(ln.text) and len(ln.text.split()) == 1 and (ln.at < 0.2 or ln is live[-1] or ln.at > 0.85):
                ln.label, ln.why = "page_number", "a number alone at the edge of the page"


SIGNATURE = re.compile(r"^(vol\.?|[ivxl]+\.?|\*?[A-Z]{1,2}\d{0,2}\*?|\d{1,2}[A-Z*]?)$")


def foot_marks(pages: dict[int, list[Line]], old: bool) -> None:
    order = sorted(pages)
    for i, n in enumerate(order):
        live = [ln for ln in pages[n] if ln.label == "body"]
        if len(live) < 5:
            continue
        last, before = live[-1], live[-2]
        below = last.box[1] > before.box[1]
        words = last.text.split()
        sign = [w for w in words if not is_number(w) or not w.strip(EDGE).isdigit()]
        alone = last.guessed or last.indent > 2 or last.short > 8
        if (
            (below or last.guessed)
            and alone
            and len(words) <= 3
            and len(" ".join(sign)) <= 9
            and all(SIGNATURE.match(w) for w in sign)
        ):
            last.label, last.why = "signature_mark", "a printer's mark alone at the foot"
        elif old and below and len(last.text.split()) <= 2 and last.short < 3 and last.indent > 8 and i + 1 < len(order):
            following = next((ln for ln in pages[order[i + 1]] if ln.label == "body"), None)
            if following and letters([following.text]).startswith(letters([last.text]).rstrip("-")):
                last.label, last.why = "catchword", "repeats the first word of the next page"


def catchwords(pages: dict[int, list[Line]]) -> None:
    """The next page's first word, set alone at the right of the foot: under the text, under the notes, or both."""
    order = sorted(pages)
    for n, after in zip(order, order[1:], strict=False):
        starts = [letters([ln.text]) for ln in pages[after] if ln.label == "body"]
        for ln in pages[n]:
            words = ln.text.split()
            while len(words) > 1 and SIGNATURE.match(words[0]):  # the printer's mark and the catchword on one row
                words = words[1:]
            said = letters(words)
            if ln.label == "body" and ln.indent > 7 and ln.short < 1.5 and len(words) <= 2 and len(said) > 1:
                if any(x.startswith(said) for x in starts):
                    ln.label, ln.why = "catchword", "repeats the first word of the next page"


ENDING = ("finis", "theend", "theendofthebook", "finisoperis")


def below_notes(pages: dict[int, list[Line]], old: bool) -> None:
    """Nothing but notes comes after a note, and in old books nothing but notes comes after the catchword."""
    for lines in pages.values():
        for col in {ln.col for ln in lines}:
            inside = False
            for ln in (x for x in lines if x.col == col):
                inside = inside or ln.label == "footnote" or (old and ln.label == "catchword" and ln.at < 0.93)
                if inside and ln.label not in REMOVED and ln.label not in ("footnote", "ending", "margin", "table"):
                    ln.label, ln.why = "footnote", "below the notes"


NOTE_START = re.compile(r"^(\d{1,3}|[*†‡§‖¶]{1,3}|\([a-z0-9]{1,2}\)|[a-z]\))$")


def starts_note(ln: Line) -> bool:
    if not ln.tokens:
        return False
    if "ref" in ln.tokens[0]:
        return True
    return bool(NOTE_START.match(ln.tokens[0]["t"].rstrip("."))) and len(ln.tokens) > 1 and ln.size < 0.95


def footnotes(pages: dict[int, list[Line]]) -> None:
    """Notes sit at the foot, in smaller type. They start with a mark, or carry on from the page before."""
    open_note = False
    for n in sorted(pages):
        live = [ln for ln in pages[n] if ln.label == "body"]
        starts = [i for i, ln in enumerate(live) if starts_note(ln) and (ln.at > 0.35 or i > 2)]
        first = None
        for i in starts:
            rest = [ln.size for ln in live[i:] if len(ln.text) > 12]
            marked_above = {t["ref"] for ln in live[:i] for t in ln.tokens if "ref" in t}
            mark = live[i].tokens[0].get("ref") or live[i].tokens[0].get("t", "").strip(".()")
            small = not rest or sum(s < 0.96 for s in rest) >= 0.7 * len(rest)
            again = any(live[k].tokens[0].get("ref") == mark for k in starts if k > i)
            if again and mark not in marked_above:  # the mark at the head of a paragraph, and its note further down
                continue
            if small or mark in marked_above:
                first = i
                break
        limit = first if first is not None else len(live)
        j = limit
        while open_note and j > 1 and live[j - 1].size < 0.93 and live[j - 1].at > 0.4:
            j -= 1
        if first is None and (j == len(live) or live[j].gap < 1.15):
            j = limit
        for k in range(j, len(live)):
            live[k].label = "footnote"
            live[k].why = (
                "small type at the foot, after a mark"
                if first is not None and k >= first
                else "carries on a note from the page before"
            )
        open_note = j < len(live) and not re.search(r"[.!?][\"'”’)]*$", live[-1].text)


LEADER = re.compile(r"(?:[.…·]\s?){4,}\s*\S")


def tables(pages: dict[int, list[Line]]) -> None:
    """Rows with wide gaps between words, one under another. Shown as a picture rather than squeezed into prose."""
    for lines in pages.values():
        row: list[Line] = []
        for ln in [*lines, None]:
            wide = False
            if ln and ln.label == "body" and not ln.guessed:
                boxes = [t["box"] for t in ln.tokens if t.get("box")]
                tall = max(1, ln.box[3] - ln.box[1])
                wide = sum(b[0] - a[2] > 1.8 * tall for a, b in zip(boxes, boxes[1:], strict=False)) >= 1
                wide = wide or bool(LEADER.search(ln.text))
            if ln and wide:
                row.append(ln)
                continue
            if len(row) >= 4:
                for r in row:
                    r.label, r.why = "table", "wide gaps in several rows together"
            row = []
        # a row that runs over two lines, or whose gap was not seen, in the middle of a table
        inside = [i for i, ln in enumerate(lines) if ln.label == "table"]
        for i, j in zip(inside, inside[1:], strict=False):
            between = lines[i + 1 : j]
            if len(between) <= 3 and all(ln.label == "body" and ln.col == lines[i].col for ln in between):
                for ln in between:
                    ln.label, ln.why = "table", "between rows of a table"


CARRIES_ON = "carries on a list entry"


def entries(pages: dict[int, list[Line]]) -> None:
    """Lists: names, dates, addresses. Each entry ends with a full stop or a number, and its further lines hang to the right."""
    for lines in pages.values():
        i, run, slip = 0, [], 0
        while i <= len(lines):
            size = entry_at(lines, i)
            if size:
                run.append((i, size))
                i, slip = i + size, 0
                continue
            slip += 1
            if slip > 1 or i >= len(lines) or lines[i].label != "body" or lines[i].bold:
                if len(run) >= 6:
                    for at, n in run:
                        for k, ln in enumerate(lines[at : at + n]):
                            before = lines[at + k - 1]
                            new = k == 0 or (before.short > 2 and before.text.endswith(".") and ln.text[:1].isupper())
                            ln.label, ln.why = "entry", "one of a list" if new else CARRIES_ON
                run, slip = [], 0
            i += 1


def entry_at(lines: list[Line], i: int) -> int:
    """How many lines the list entry starting here has, or 0 if none starts here. All the lines hung under the first belong to it."""
    if (
        i >= len(lines)
        or lines[i].label != "body"
        or lines[i].bold
        or not (lines[i].text[:1].isupper() or lines[i].text[:1].isdigit())
    ):
        return 0
    first, n = lines[i], 1
    tall = first.box[3] - first.box[1]
    while i + n < len(lines) and n < 15:
        ln = lines[i + n]
        hung = 0.5 * tall < ln.box[0] - first.box[0] < 6 * tall
        if ln.label != "body" or ln.bold or ln.caps or ln.col != first.col or ln.gap > 2.2 or not hung:
            break
        n += 1
    return n if re.search(r"[.\d][)\]\"”’]*$", lines[i + n - 1].text) else 0


def printed_numbers(pages: dict[int, list[Line]], scope: Iterable[int]) -> dict[int, str]:
    """Each page's printed number: read where it is printed, worked out between pages that agree, never made up at the ends."""
    seen: dict[int, tuple[str, int]] = {}
    for n, lines in pages.items():
        for ln in lines:
            if ln.label in ("running_head", "page_number", "contents", "illustrations_list", "imprint"):
                words = ln.text.split()
                for w in {words[0], words[-1]} if ln.label == "running_head" else {words[0]} if len(words) == 1 else set():
                    w = w.strip(EDGE)
                    if re.fullmatch(r"\d{1,4}", w):
                        seen.setdefault(n, ("arabic", int(w)))
                    elif is_number(w) and w.islower():
                        seen.setdefault(n, ("roman", roman_value(w)))
    votes = collections.Counter((style, v - n) for n, (style, v) in seen.items())
    good = {
        n: (style, v)
        for n, (style, v) in seen.items()
        if votes[(style, v - n)] >= 3 or (style == "roman" and votes[(style, v - n)] >= 1)
    }
    out: dict[int, str] = {}
    numbered = sorted(good)
    for n in scope:
        if n in good:
            style, v = good[n]
        else:
            before = next((m for m in reversed(numbered) if m < n), None)
            after = next((m for m in numbered if m > n), None)
            if before and after and good[before][0] == good[after][0] and good[before][1] - before == good[after][1] - after:
                style, v = good[before][0], good[before][1] + n - before
            elif after and good[after][0] == "arabic" and 0 < good[after][1] - (after - n) and after - n <= 2:
                style, v = "arabic", good[after][1] - (after - n)
            else:
                continue
        out[n] = str(v) if style == "arabic" else roman(v)
    return out


def roman(v: int) -> str:
    out = ""
    for value, s in (
        (1000, "m"),
        (900, "cm"),
        (500, "d"),
        (400, "cd"),
        (100, "c"),
        (90, "xc"),
        (50, "l"),
        (40, "xl"),
        (10, "x"),
        (9, "ix"),
        (5, "v"),
        (4, "iv"),
        (1, "i"),
    ):
        while v >= value:
            out, v = out + s, v - value
    return out


def open_lines(pages: dict[int, list[Line]]) -> list[Line]:
    """Lines that do not look like plain running text."""
    out = []
    for lines in pages.values():
        live = [ln for ln in lines if ln.label == "body"]
        for i, ln in enumerate(live):
            named = HEADING.match(ln.text)
            odd = bool(named and named.group(2) and len(ln.text) < 90 and (i == 0 or ln.gap > 1.3))
            odd = odd or (i == 0 and len(live) > 1 and live[1].gap > 1.4 and ln.at > 0.12 and len(ln.text) < 90)
            odd = (
                odd
                or ln.bold
                or (ln.caps and len(ln.text) > 3)
                or ln.centred
                or HEADING.match(ln.text) is not None
                and ln.short > 3
            )
            odd = odd or (not ln.guessed and ln.size > 1.2) or (ln.size < 0.9 and len(ln.text) > 20)
            odd = odd or (ln.gap > 1.7 and ln.short > 5) or (i == 0 and ln.at > 0.2 and (ln.short > 3 or ln.indent > 3))
            odd = odd or ln.indent > 3.5 or not any(c.isalnum() for c in ln.text)
            odd = odd or (ln.indent > 0.8 and ln.short > 2.5 and i + 1 < len(live) and live[i + 1].indent > 0.8)
            odd = odd or (ln.indent > 0.8 and i > 0 and live[i - 1].indent > 0.8 and live[i - 1].short > 2.5 and ln.short > 2.5)
            odd = odd or all(t.get("i") for t in ln.tokens if "t" in t) and ln.short > 2
            odd = odd or (i > 0 and BARE.fullmatch(live[i - 1].text.strip()) is not None and ln.gap > 1.5)
            if letters([ln.text]) in ENDING:
                ln.label, ln.why = "ending", "says so"
            elif odd:
                out.append(ln)
    return out


def shape_step(lines: list[Line]) -> float:
    """The usual distance between lines on this page."""
    rows = [ln for ln in lines if not ln.guessed and len(ln.text) > 15]
    steps = sorted(b.box[3] - a.box[3] for a, b in zip(rows, rows[1:], strict=False) if b.box[3] > a.box[3])
    return float(steps[len(steps) // 2]) if steps else 60.0


def captions(lines: list[Line], drawn: list[list[int]]) -> None:
    """The few short or centred lines right under a picture."""
    step = shape_step(lines)
    for box in drawn:
        bottom, taken = box[3], 0
        for ln in sorted(lines, key=lambda x: x.box[1]):  # down the page: in two columns the caption comes last in reading order
            under = ln.label == "body" and not ln.guessed and ln.box[0] < box[2] and ln.box[2] > box[0]
            if not under or not -0.5 * step < ln.box[1] - bottom:
                continue
            near = ln.box[1] - bottom < (4 if not taken else 0.9) * step
            dates = taken and not any(c.isalpha() for c in ln.text)  # years under the names
            inside = ln.box[0] > box[0] - 2 * step and ln.box[2] < box[2] + 2 * step
            if not near or not inside or taken >= 5 or not (ln.centred or ln.short > 4 or ln.caps or ln.bold or dates):
                break
            ln.label, ln.why = "caption", "right under a picture"
            bottom, taken = ln.box[3], taken + 1


UNCHECKED = "a rule, unchecked"


def guess_all(pages: dict[int, list[Line]], asked: list[Line]) -> None:
    """Labels from rules alone, when no model may be asked. Plain text unless something says otherwise."""
    wanted = {id(ln) for ln in asked}
    for lines in pages.values():
        above: Line | None = None
        for ln in lines:
            if id(ln) in wanted:
                ln.label, ln.why = guess_after(ln, above), UNCHECKED
            if ln.label not in REMOVED:
                above = ln


BARE = re.compile(r"(?i)(chapter|book|part)\s+([ivxlcdm]+|\d+)\W*")  # a number and no title


def guess_after(ln: Line, above: Line | None) -> str:
    said = HEADING.match(ln.text)
    headed = (
        above is not None and above.label in ("chapter_heading", "section_heading", "heading_continued") and above.col == ln.col
    )
    apart = ln.centred or ln.caps or ln.bold
    if not any(c.isalnum() for c in ln.text):
        return "ornament"
    if BARE.fullmatch(ln.text.strip()) and (apart or ln.short > 2):
        return "chapter_heading"
    if said and said.group(2) and len(ln.text) < 90 and (apart or ln.short > 2) and ln.gap > 1.2:
        return "chapter_heading"
    if (
        headed
        and above
        and BARE.fullmatch(above.text.strip())
        and len(ln.text) < 90
        and not re.match(r"[\"'“‘]|.*,$", ln.text)  # a verse set at the head of the chapter
        and ln.gap < 4
    ):
        return "heading_continued"  # the title under a bare chapter number
    if headed and above and apart and ln.gap < 3.2 and len(ln.text) < 90 and (ln.caps == above.caps or HEADING.match(above.text)):
        return "heading_continued"
    if apart and ln.gap > 1.25 and len(ln.text) < 80 and not re.search(r"[,;]$", ln.text) and len(key(ln.text)) > 3:
        return "section_heading"
    if above is not None and above.label == "verse" and ln.short > 2 and ln.gap < 1.5:
        return "verse"
    if above is not None and above.col == ln.col and above.short < 1 and ln.gap < 1.3:
        return "body"  # the line above is full: this is the rest of it
    return "verse" if 1.2 < ln.indent < 9 and ln.short > 2.5 and ln.text[:1].isupper() and not ln.centred else "body"


def guess(ln: Line) -> str:
    if not any(c.isalnum() for c in ln.text):
        return "ornament"
    if HEADING.match(ln.text) and ln.short > 2 or (ln.centred or ln.caps) and ln.gap > 1.4 and len(ln.text) < 70:
        return "chapter_heading"
    return "verse" if ln.indent > 1.5 and ln.short > 3 else "quote" if ln.size < 0.92 else "body"


PROMPT = """These are lines from a printed book, found by a program that could not tell what each one is. Give each line a label.

Book: {title}, by {author}
{contents}
Labels:
chapter_heading: the title or number of a chapter, or of a division as large as one (preface, introduction, part, appendix)
section_heading, sub_heading: headings inside a chapter, one and two levels down
heading_continued: a further line of the heading directly above it
body: ordinary running text, including a paragraph that is merely indented or the short last line of one
quote: a passage of prose set apart from the text; verse: a line of poetry; epigraph: a motto under a title
attribution: the name or source under a quotation, letter or preface; caption: words belonging to a picture
ornament: a printer's decoration; printer_line: the printer's name and address, as on the back of a title page; running_head: the title repeated at the top of a page; page_number; signature_mark: a \
printer's letter or number at the foot; catchword: in old books, the first word of the next page, alone at the right of the foot; footnote: part of a note at the foot of the page
unknown: you cannot tell. Use it rather than guess.

For each line you get: its id, page image, position down the page (0 top, 1 foot), space above in line steps (1 is normal), indent and \
distance from the right margin in ems, type size against the body (1 is normal), flags, and the text. Lines marked "-" are neighbours \
for context and need no label.

{lines}"""


def ask_model(
    book: Book, ctx: Context, pages: dict[int, list[Line]], scope: dict[int, dict], asked: list[Line], printed: dict[int, str]
) -> None:
    contents = [ln.text for n in scope if scope[n]["kind"] == "contents" for ln in pages[n]]
    about = {
        "title": book.details["title"] or "unknown",
        "author": book.details["author"] or "unknown",
        "contents": "Its printed table of contents:\n" + "\n".join(contents[:200]) + "\n" if contents else "",
    }
    wanted = {id(ln) for ln in asked}
    groups: list[list[Line]] = [[]]
    for n in sorted(pages):
        here = [ln for ln in pages[n] if id(ln) in wanted]
        if len(groups[-1]) + len(here) > GROUP and groups[-1]:
            groups.append([])
        groups[-1] += here
    batches: list[tuple[str, str, dict[str, Line]]] = []
    for group in (x for x in groups if x):
        rows, ids, by_page = [], {}, collections.defaultdict(list)
        for ln in group:
            by_page[ln.page].append(ln)
        for n, mine in by_page.items():
            live = [ln for ln in pages[n] if ln.label == "body"]
            show = set()
            for ln in mine:
                i = live.index(ln)
                show |= {j for j in (i - 1, i, i + 1) if 0 <= j < len(live)}
            for j in sorted(show):
                ln = live[j]
                if id(ln) in wanted:
                    ident = f"{n}.{ln.id}"
                    ids[ident] = ln
                    flags = [
                        f
                        for f, on in (
                            ("capitals", ln.caps),
                            ("bold", ln.bold),
                            ("centred", ln.centred),
                            ("first on page", j == 0),
                            ("italic", bool(ln.tokens) and all(t.get("i") for t in ln.tokens if "t" in t)),
                        )
                        if on
                    ]
                    rows.append(
                        f"{ident} | p{n} | at {ln.at:.2f} | above {ln.gap} | indent {ln.indent} | right {ln.short} | size {ln.size} | "
                        f"{', '.join(flags) or '-'} | {ln.text[:110]}"
                    )
                else:
                    rows.append(f"- | p{n} | {ln.text[:60]}")
        prompt = PROMPT.format(lines="\n".join(rows), **about)
        batches.append((digest(VERSION, prompt, claude.SONNET), prompt, ids))

    saved = book.read_json("decisions", "labels.json", default={})
    lock = threading.Lock()

    def fetch(batch: tuple[str, str, dict[str, Line]]) -> None:
        k, prompt, ids = batch
        ctx.check_cancelled()
        got = claude.label(ctx, prompt, list(ids), MODEL_LABELS) or claude.label(ctx, prompt, list(ids), MODEL_LABELS)
        if got:
            with lock:
                saved[k] = got
                book.write_json(saved, "decisions", "labels.json")

    if not ctx.free:
        with cf.ThreadPoolExecutor(4) as pool:
            for i, _ in enumerate(pool.map(fetch, [b for b in batches if b[0] not in saved])):
                ctx.progress("label", i + 1, len(batches))
    for k, _, ids in batches:
        got = saved.get(k, {})
        if ctx.free and not got:  # what was said before about the same lines still holds
            got = {ident: lab for old in saved.values() for ident, lab in old.items()}
            guess_all(pages, [ln for ident, ln in ids.items() if ident not in got])
            ids = {ident: ln for ident, ln in ids.items() if ident in got}
        for ident, ln in ids.items():
            check_label(ln, got.get(ident, "unknown"))


def check_label(ln: Line, said: str) -> None:
    """A label the measurements contradict is not taken on trust."""
    if said == "unknown":
        ln.label, ln.why = guess(ln), "unsure"
    elif (
        said == "footnote"
        and ln.at < 0.4
        or said in ("running_head", "page_number")
        and 0.25 < ln.at < 0.8
        or said == "signature_mark"
        and len(ln.text) > 20
        or said == "ornament"
        and len(key(ln.text)) > 6
    ):
        ln.label, ln.why = guess(ln), f"unsure: the model said {said}, which does not fit its place"
    else:
        ln.label, ln.why = said, "the model"
