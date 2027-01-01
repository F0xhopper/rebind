"""Lines taken together: lists, verse, and the order two columns are read in. One line alone does not show any of them."""

from __future__ import annotations

import re

from .measure import Line

REMOVED = {"running_head", "page_number", "signature_mark", "catchword", "ornament", "printer_line"}
HEADING = re.compile(
    r"^(chapter|chap|book|part|section|lecture|letter|canto|act|scene|sermon|essay|appendix|volume)\b\.?\s*"
    r"([ivxlcdm]+|\d+|the\s+\w+|one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|last)?\b\.?",
    re.I,
)
BARE = re.compile(r"(?i)(chapter|chap\.?|book|part)\s+([ivxlcdm]+|\d+)\W*")  # a number and no title
LEADER = re.compile(r"(?:[.…·]\s?){4,}\s*\S")
FINISHED = re.compile(r"[.!?:][\"'”’)\]]*$")
CAPITAL = re.compile(r"^(?:\[\?\]\s)?[\"“‘' (]*[A-ZÆŒÀ-ÖØ-Þ]")  # [?]: the number of a stanza that nobody could read
DITTO = re.compile(r"^(?:[„〃]|,,|,\s)")
# a ditto mark, or a year and a dash: always a new item
OPENS = re.compile(r"^(?:[„〃]|,,|,\s|[\d\[\]?]{4,6}(?:\s*\(about\))?\.?\s?[—–-])")


# Lists

CARRIES_ON = "carries on a list entry"


def entries(pages: dict[int, list[Line]]) -> None:
    """Lists: names, dates, addresses. Most entries end with a full stop or a number, and their further lines hang to the right."""
    for lines in pages.values():
        i, run, slip = 0, [], 0
        while i <= len(lines):
            size, ended = entry_at(lines, i)
            if ended or (run and size > 1):  # within a list, an entry hung under its first line may lack the stop
                run.append((i, size, ended))
                i, slip = i + size, 0
                continue
            slip += 1
            if slip > 1 or i >= len(lines) or lines[i].label != "body" or lines[i].bold:
                whole = sum(e for _, _, e in run)
                if whole >= 6 and whole >= 0.7 * len(run):
                    for at, n, _ in run:
                        mark_entry(lines, at, n)
                run, slip = [], 0
            i += 1


def mark_entry(lines: list[Line], at: int, n: int) -> None:
    for k, ln in enumerate(lines[at : at + n]):
        before = lines[at + k - 1]
        new = k == 0 or OPENS.match(ln.text) or (before.short > 2 and before.text.endswith(".") and ln.text[:1].isupper())
        ln.label, ln.why = "entry", "one of a list" if new else CARRIES_ON


def entry_at(lines: list[Line], i: int) -> tuple[int, bool]:
    """How many lines the list entry starting here has (0 if none starts here), and whether it ends as an entry should.
    All the lines hung under the first belong to it."""
    if i >= len(lines):
        return 0, False
    first, n = lines[i], 1
    opens = first.text[:1].isupper() or first.text[:1].isdigit() or DITTO.match(first.text)
    said = HEADING.match(first.text)
    titled = bool(said and said.group(2)) and len(first.text) < 40
    if first.label != "body" or first.bold or first.caps or not opens or titled:
        return 0, False
    tall, dated = first.box[3] - first.box[1], OPENS.match(first.text)
    while i + n < len(lines) and n < 15:
        ln = lines[i + n]
        aside = ln.box[0] - first.box[0]
        hung = 0.5 * tall < aside < 6 * tall
        if dated and -1.5 * tall < aside <= 0.5 * tall:  # not hung, but the next item would open with its own mark
            hung = not (lines[i + n - 1].short > 2 and FINISHED.search(lines[i + n - 1].text))
        if (
            ln.label != "body"
            or (ln.bold and ln.gap > 1.3)
            or ln.caps
            or ln.col != first.col
            or ln.gap > 2.2
            or not hung
            or OPENS.match(ln.text)
        ):
            break
        n += 1
    return n, bool(re.search(r"[.\d][)\]\"”’]*$", lines[i + n - 1].text))


# Verse

TURN = "carries on a line of verse"
VERSE = "a passage of verse"


def verses(pages: dict[int, list[Line]]) -> None:
    """Verse, found as a passage and not line by line. Prose stops short of the right margin only where a sentence ends.
    Lines that each begin with a capital and stop short in mid-sentence are verse, however wide the passage is set and
    whether or not it is indented. A word or two hung under a full line is the end of that line, turned over."""
    for lines in pages.values():
        i = 0
        while i < len(lines):
            i = stretch(lines, i) if free(lines[i]) and CAPITAL.match(lines[i].text) else i + 1
        between(lines)


def free(ln: Line) -> bool:
    """Plain text that nothing else has claimed, and no row of figures."""
    plain = ln.label == "body" and not ln.guessed and not ln.bold and not ln.caps and not (ln.size >= 1.25 and ln.centred)
    return plain and not LEADER.search(ln.text) and not re.search(r"\d[.,;]?$|\.\s?\.\s?\.|…", ln.text)


def stretch(lines: list[Line], i: int) -> int:
    """Look at the lines from i on that go on beginning with capitals, and mark the verse in them. Returns where to look next."""
    first, heads, turns, j = lines[i], [i], set(), i + 1
    while j < len(lines):
        ln = lines[j]
        if not free(ln) or ln.col != first.col or ln.gap > 2.6 or ln.box[3] < lines[j - 1].box[1]:
            break
        words = len(ln.text.split())
        if CAPITAL.match(ln.text):
            heads.append(j)
        elif j - 1 not in turns and (words <= 2 or words <= 3 and ln.short > 3):
            turns.add(j)
        else:
            break
        j += 1

    def short(k: int) -> bool:
        return k + 1 in turns or lines[k].short > 1.0

    def end(k: int) -> str:
        return lines[k + 1].text if k + 1 in turns else lines[k].text

    ragged = sorted(lines[k].indent for k in heads if short(k))
    edge = ragged[len(ragged) // 2] if ragged else 0.0  # where the lines of the verse begin
    parts: list[list[int]] = [[]]
    for k in heads:
        ln = lines[k]
        # a full line belongs only if it starts where the verse starts; in verse set in from the margin, so must a turned one
        fits = abs(ln.indent - edge) < 0.45 or (edge < 0.5 and ln.indent < 0.5)
        # an opening quotation mark hangs to the left of the verse it opens
        fits = fits or (not parts[-1] and ln.text[:1] in "\"“‘'" and 0 < edge - ln.indent < 2.2)
        apart = ln.indent > edge + 3 and parts[-1]  # a name set to the right under the verse
        opens = not parts[-1] and re.search(r":\s?[—–-]*$", end(k))  # the prose that leads into it
        if (fits or (short(k) and k + 1 not in turns and ln.indent > edge - 1.3)) and not apart and not opens:
            parts[-1].append(k)
        elif parts[-1]:
            parts.append([])
    after = lines[j] if j < len(lines) else None
    runs_on = (
        after is not None and after.label == "body" and after.col == first.col and after.gap < 1.6 and after.text[:1].islower()
    )
    done = i + 1
    for part in (p for p in parts if p):
        carried = runs_on and part[-1] == heads[-1]
        if carried and not short(part[-1]):  # the first line of the prose that follows
            part.pop()
            carried = False
        if not part:
            continue
        ends = [(short(k), not FINISHED.search(end(k))) for k in part]
        cut = sum(a and b for a, b in ends[:-1])
        inset = all(lines[k].indent > 0.4 for k in part)  # no line of it reaches out to the margin
        if edge >= 0.5 and inset and len(part) >= 3 and cut >= 1 and sum(a for a, _ in ends) >= 0.66 * len(part):
            verse = not carried
        elif len(part) >= 4:
            verse = cut >= 2 and cut >= 0.2 * (len(part) - 1)
        else:  # a couplet or a triplet must be set in from the margin, and every line of it short
            verse = len(part) >= 2 and cut >= 1 and all(a for a, _ in ends) and inset and not carried
        if verse:
            for k in part:
                lines[k].label, lines[k].why = "verse", VERSE
                if k + 1 in turns:
                    lines[k + 1].label, lines[k + 1].why = "verse", TURN
            done = max(done, part[-1] + 1)
    return done


def between(lines: list[Line]) -> None:
    """A few lines left between two stretches of verse, beginning where the verse begins, are verse too."""
    i = 0
    while i < len(lines):
        if lines[i].label != "verse" or i + 1 >= len(lines) or not free(lines[i + 1]):
            i += 1
            continue
        j = i + 1
        while j < len(lines) and j - i <= 7 and free(lines[j]) and lines[j].col == lines[i].col and lines[j].gap < 2.6:
            j += 1
        if j < len(lines) and j - i <= 7 and lines[j].label == "verse" and lines[j].col == lines[i].col and lines[j].gap < 2.6:
            around = [x.indent for x in (lines[i], lines[j]) if x.why != TURN] or [lines[i].indent]
            inner = lines[i + 1 : j]
            lined_up = all(min(abs(x.indent - a) for a in around) < 0.45 for x in inner if CAPITAL.match(x.text))
            if lined_up and all(len(x.text.split()) <= 3 for x in inner if not CAPITAL.match(x.text)):
                for x in inner:
                    x.label, x.why = "verse", VERSE if CAPITAL.match(x.text) else TURN
        i = j


# The order of two columns

TITLES = re.compile(r"(?i)\b(?:mr|mrs|messrs|dr|rev|st|esq|capt|col|hon|wm|thos|jno|geo|chas|no|[a-z])\.$")


def seam(a: Line | None, b: Line | None) -> float:
    """How well the text reads on from line a to line b: above 0 it runs on, below 0 it is cut."""
    if a is None or b is None:
        return 0.0
    unfinished = (not FINISHED.search(a.text) or bool(TITLES.search(a.text))) and a.short < 1.5
    low = b.text[:1].islower()
    if unfinished:
        return 2.0 if low else -2.0 if b.indent > 0.5 or b.caps or b.bold else 0.5
    return -2.0 if low else 0.0


Parts = list[tuple[tuple[int, int], list[Line]]]


def orders(lines: list[Line], drawn: list[list[int]], gutter: float | None, width: int) -> tuple[Parts, Parts, float] | None:
    """Two columns with a picture set across both. The lines as the reader gave them, in runs of one column on one side of the
    picture, and how much better the text reads when each column is carried on past the picture than when the page is read
    across above the picture and again below it."""
    across = [b for b in drawn if gutter is not None and b[0] < gutter - 0.12 * width and b[2] > gutter + 0.12 * width]
    if gutter is None or not across:
        return None
    parts: Parts = []
    for ln in lines:
        if ln.col not in (1, 2) or ln.guessed or ln.label in REMOVED:
            if parts:
                parts[-1][1].append(ln)  # what runs across the page stays with the text it was read after
            else:
                parts.append(((0, 0), [ln]))
            continue
        where = (sum((b[1] + b[3]) / 2 < (ln.box[1] + ln.box[3]) / 2 for b in across), ln.col)
        if parts and parts[-1][0] == where:
            parts[-1][1].append(ln)
        else:
            parts.append((where, [ln]))
    head = [p for p in parts if p[0] == (0, 0)]
    rest = [p for p in parts if p[0] != (0, 0)]
    if len({p[0] for p in rest}) != len(rest) or len(rest) < 3:
        return None  # a column read in two goes, or nothing to choose between
    return head, rest, reads(by_column(rest)) - reads(by_band(rest))


def by_column(rest: Parts) -> Parts:
    return sorted(rest, key=lambda p: (p[0][1], p[0][0]))


def by_band(rest: Parts) -> Parts:
    return sorted(rest, key=lambda p: (p[0][0], p[0][1]))


def reads(order: Parts) -> float:
    def text(p: tuple[tuple[int, int], list[Line]]) -> list[Line]:
        return [x for x in p[1] if x.col and x.label == "body"]

    ends = [((text(p) or [None])[0], (text(p) or [None])[-1]) for p in order]
    return sum(seam(a[1], b[0]) for a, b in zip(ends, ends[1:], strict=False))


def in_order(
    pages: dict[int, list[Line]], drawn: dict[int, list[list[int]]], gutters: dict[int, float | None], scope: dict
) -> None:
    """The reader may go across the page above a picture and again below it where the print carries each column on past the
    picture, or the other way about. The text says which: the order whose joins run on in mid-sentence is the printed one.
    Where a page's joins all fall between paragraphs, the book's other pages decide. Otherwise nothing moves."""
    found = {n: orders(pages[n], drawn[n], gutters[n], scope[n]["width"]) for n in pages}
    clear = [f[2] for f in found.values() if f and abs(f[2]) >= 1.5]
    habit = 0.0
    if len(clear) >= 2 and sum(c > 0 for c in clear) >= 0.8 * len(clear):
        habit = 1.0
    elif len(clear) >= 2 and sum(c < 0 for c in clear) >= 0.8 * len(clear):
        habit = -1.0
    for n, f in found.items():
        if not f:
            continue
        head, rest, better = f
        way = better if abs(better) >= 1.5 else habit
        want = by_column(rest) if way > 0 else by_band(rest) if way < 0 else rest
        if reads(want) >= reads(rest):
            pages[n][:] = [ln for p in head + want for ln in p[1]]
