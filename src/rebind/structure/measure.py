"""The shape of a page: margins, type size, indents and gaps, worked out from word boxes."""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from ..text import plain


@dataclass
class Line:
    page: int
    id: str
    tokens: list[dict]
    box: list[int]
    margin: bool = False
    guessed: bool = False
    size: float = 1.0  # width of a letter against the book's body type
    indent: float = 0.0  # from the left margin, in ems
    short: float = 0.0  # from the right margin, in ems
    gap: float = 1.0  # distance from the line above, in usual line steps
    at: float = 0.0  # height on the page, 0 at the top and 1 at the foot
    caps: bool = False
    label: str = "body"
    why: str = ""
    text: str = field(default="")
    weight: float = 1.0  # thickness of the strokes against the page's usual line: headings in bold are 1.4 and over
    starts: bool | None = None  # whether a block begins here, as seen on the page; None if nobody has looked
    col: int = 0  # 1 and 2 are the left and right columns; 0 runs across the page

    @property
    def bold(self) -> bool:
        return self.weight >= 1.4 and sum(c.isalpha() for c in self.text) > 3

    @property
    def centred(self) -> bool:
        return (
            self.indent > 1.2 and self.short > 1.2 and abs(self.indent - self.short) < max(1.5, 0.25 * (self.indent + self.short))
        )


@dataclass
class Shape:
    """What is usual in this book."""

    letter: float
    step: float
    width: float


def steady(tokens: list[dict], box: list[int] | None) -> list[int] | None:
    """A line's box no taller than the words on it. The checking engine sometimes boxes two printed lines as one, and a word
    may be placed on the wrong line; either would stretch the box, and with it the space measured above the next line."""
    boxes = [t["box"] for t in tokens if t.get("box")]
    if not box or not boxes:
        return box
    tall = statistics.median(b[3] - b[1] for b in boxes)
    if box[3] - box[1] <= 1.5 * tall:
        return box
    mids = [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in boxes]
    leans = [(y2 - y1) / (x2 - x1) for i, (x1, y1) in enumerate(mids) for x2, y2 in mids[i + 1 :] if abs(x2 - x1) > 4 * tall]
    lean = statistics.median(leans) if len(leans) >= 3 else 0.0
    lean = lean if abs(lean) < 0.06 else 0.0
    level = statistics.median(y - lean * x for x, y in mids)
    on = [b for b, (x, y) in zip(boxes, mids, strict=True) if abs(y - lean * x - level) < 0.6 * tall]
    if len(on) < 0.6 * len(boxes):
        return box
    return [box[0], min(b[1] for b in on), box[2], max(b[3] for b in on)]


def load(text: dict) -> list[Line]:
    out = []
    for ln in text["lines"]:
        words = plain(ln["tokens"])
        letters = [c for c in words if c.isalpha()]
        out.append(
            Line(
                text["n"],
                ln["id"],
                ln["tokens"],
                steady(ln["tokens"], ln["box"]) or [0, 0, 0, 0],
                bool(ln.get("margin")),
                bool(ln.get("guessed")) or not ln["box"],
                caps=len(letters) > 2 and sum(c.isupper() for c in letters) > 0.85 * len(letters),
                text=words,
            )
        )
    return out


def weigh(path: Path, lines: list[Line]) -> None:
    """How heavy each line's type is: the average width of a run of ink along the rows of the picture."""
    here = [ln for ln in lines if not ln.guessed]
    if len(here) < 8:
        return
    with Image.open(path) as im:
        page = np.asarray(im.convert("L"))
    found = {}
    for ln in here:
        part = page[max(0, ln.box[1]) : ln.box[3], max(0, ln.box[0]) : ln.box[2]]
        if part.size < 200:
            continue
        ink = np.pad(part < (float(part.min()) + float(np.percentile(part, 90))) / 2, ((0, 0), (1, 0)))
        found[ln.id] = float(ink.sum() / max(1, (ink[:, 1:] & ~ink[:, :-1]).sum()))
    usual = statistics.median(found.values()) if found else 0
    for ln in here:
        if usual and ln.id in found:
            ln.weight = round(found[ln.id] / usual, 2)


def letter_width(ln: Line) -> float:
    """Average width of a letter, measured inside words so that wide spacing between words does not count."""
    total = chars = 0
    for t in ln.tokens:
        if t.get("box") and t.get("s") == "agreed" and len(t["t"]) > 2:
            total += t["box"][2] - t["box"][0]
            chars += len(t["t"])
    return total / chars if chars >= 6 else 0.0


def book_shape(pages: dict[int, list[Line]]) -> Shape:
    letters = [w for lines in pages.values() for ln in lines if len(ln.text) > 30 and not ln.caps and (w := letter_width(ln))]
    steps = []
    for lines in pages.values():
        rows = [ln for ln in lines if not ln.guessed and len(ln.text) > 25]
        steps += [b.box[3] - a.box[3] for a, b in zip(rows, rows[1:], strict=False) if 0 < b.box[3] - a.box[3]]
    widths = [ln.box[2] - ln.box[0] for lines in pages.values() for ln in lines if len(ln.text) > 30]
    return Shape(statistics.median(letters or [20.0]), statistics.median(steps or [60.0]), statistics.median(widths or [1000.0]))


def find_gutter(second: dict, width: int, least: float = 0.15) -> float | None:
    """The empty strip between two columns of text, if the page has one. Words of a single column cross every strip."""
    words = [w["box"] for ln in second["lines"] for w in ln["words"] if len(w["text"]) > 1]
    if len(words) < 120:
        return None
    best = None  # fewest words in the way, then the widest strip
    for k in range(76, 125):
        x = k / 200 * width
        left, right = sorted(b[2] for b in words if b[2] <= x), sorted(b[0] for b in words if b[0] >= x)
        crossed = len(words) - len(left) - len(right)
        if min(len(left), len(right)) > least * len(words) and crossed < 0.015 * len(words):
            edges = left[int(0.98 * len(left))], right[int(0.02 * len(right))]
            if best is None or (crossed, edges[0] - edges[1]) < best[0]:
                best = (crossed, edges[0] - edges[1]), sum(edges) / 2
    return best[1] if best else None


def set_columns(lines: list[Line], gutter: float | None) -> None:
    if gutter is not None and sum(ln.margin for ln in lines) > 12:  # the reader took a whole column for a note in the margin
        for ln in lines:
            ln.margin = False
    for ln in lines:
        if gutter is not None and not ln.margin:
            slack = max(0.3 * (ln.box[3] - ln.box[1]), 0.06 * (ln.box[2] - ln.box[0]))  # a hanging line may reach into the gutter
            ln.col = 1 if ln.box[2] <= gutter + slack else 2 if ln.box[0] >= gutter - slack else 0


def slope(points: list[tuple[float, float]]) -> float:
    """How far an edge leans, as the middle of the slopes between far-apart lines. A few indented lines do not move it."""
    pts = points[:: max(1, len(points) // 40)]
    s = [(x2 - x1) / (y2 - y1) for i, (x1, y1) in enumerate(pts) for x2, y2 in pts[i + 1 :] if y2 - y1 > 200]
    m = statistics.median(s) if len(s) > 10 else 0.0
    return m if abs(m) < 0.06 else 0.0


def fill(lines: list[Line], shape: Shape, height: int) -> None:
    """Indent, shortness, gap and size of every line of a page, each column measured by itself."""
    if any(ln.col for ln in lines):
        for col in (1, 2):
            fill_column([ln for ln in lines if ln.col == col], shape, height)
        across = [ln for ln in lines if not ln.col]
        sides = [ln.box for ln in lines if not ln.guessed] or [[0, 0, 0, 0]]
        left, right = min(b[0] for b in sides), max(b[2] for b in sides)
        whole = Shape(shape.letter, shape.step, max(1.0, right - left))
        fill_column(across, whole, height, (left, right))
        above = None  # space above is measured down the page, whichever column the line is in
        for ln in lines:
            over = [x for x in lines if x is not ln and not x.guessed and x.box[3] < ln.box[3] - 0.5 * shape.step]
            over = [x for x in over if not ln.col or x.col in (0, ln.col)]
            above = max(over, key=lambda x: x.box[3], default=None)
            ln.gap = round((ln.box[3] - above.box[3]) / shape.step, 2) if above and not ln.guessed else 1.0
    else:
        fill_column(lines, shape, height)


def fill_column(lines: list[Line], shape: Shape, height: int, edges: tuple[float, float] | None = None) -> None:
    em = 2 * shape.letter
    wide = [ln for ln in lines if not ln.guessed and not ln.margin and ln.box[2] - ln.box[0] > 0.72 * shape.width] or [
        ln for ln in lines if not ln.guessed
    ]
    lean = slope([(ln.box[2], ln.box[1]) for ln in wide]) or slope([(ln.box[0], ln.box[1]) for ln in wide])
    lefts = sorted(ln.box[0] - lean * ln.box[1] for ln in wide)
    rights = sorted(ln.box[2] - lean * ln.box[1] for ln in wide)
    left, right = edge(lefts, em), -edge(sorted(-r for r in rights), em)
    if right - left < 0.8 * shape.width:  # a page of short lines: trust the usual width, centred on what is there
        mid = (left + right) / 2 if lefts else 0
        left, right = mid - shape.width / 2, mid + shape.width / 2
    if edges:
        left, right, lean = *edges, 0.0
    above = None
    for ln in lines:
        x0, x1 = ln.box[0] - lean * ln.box[1], ln.box[2] - lean * ln.box[1]
        ln.indent, ln.short = round((x0 - left) / em, 2), round((right - x1) / em, 2)
        w = letter_width(ln)
        ln.size = round(w / shape.letter, 2) if w else 1.0
        ln.gap = round((ln.box[3] - above.box[3]) / shape.step, 2) if above is not None and not ln.guessed else 1.0
        ln.at = round((ln.box[1] + ln.box[3]) / 2 / max(1, height), 4)
        if not ln.guessed and not ln.margin:
            above = ln


def edge(xs: list[float], em: float) -> float:
    """The margin: the leftmost place where several lines start, not the leftmost line."""
    if not xs:
        return 0.0
    need = max(2, len(xs) // 5) if len(xs) > 3 else 1
    for i, x in enumerate(xs):
        here = [y for y in xs[i:] if y - x < 0.5 * em]
        if len(here) >= need:
            return statistics.median(here)
    return statistics.median(xs)
