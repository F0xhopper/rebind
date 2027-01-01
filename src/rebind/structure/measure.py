"""The shape of a page: margins, type size, indents and gaps, worked out from word boxes."""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field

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
                ln["box"] or [0, 0, 0, 0],
                bool(ln.get("margin")),
                bool(ln.get("guessed")) or not ln["box"],
                caps=len(letters) > 2 and sum(c.isupper() for c in letters) > 0.85 * len(letters),
                text=words,
            )
        )
    return out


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


def slope(points: list[tuple[float, float]]) -> float:
    """How far an edge leans, as the middle of the slopes between far-apart lines. A few indented lines do not move it."""
    pts = points[:: max(1, len(points) // 40)]
    s = [(x2 - x1) / (y2 - y1) for i, (x1, y1) in enumerate(pts) for x2, y2 in pts[i + 1 :] if y2 - y1 > 200]
    m = statistics.median(s) if len(s) > 10 else 0.0
    return m if abs(m) < 0.06 else 0.0


def fill(lines: list[Line], shape: Shape, height: int) -> None:
    """Indent, shortness, gap and size of every line of a page."""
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


def two_columns(second: dict, width: int) -> bool:
    """Whether most of a page's lines sit side by side in two halves."""
    rows = [ln["box"] for ln in second["lines"] if len(ln["words"]) >= 3]
    if len(rows) < 30:
        return False
    lo, hi = min(b[0] for b in rows), max(b[2] for b in rows)
    mid, slack = (lo + hi) / 2, 0.03 * width
    left = [b for b in rows if b[2] < mid + slack]
    right = [b for b in rows if b[0] > mid - slack]
    return len(left) > 0.3 * len(rows) and len(right) > 0.3 * len(rows) and len(left) + len(right) > 0.85 * len(rows)
