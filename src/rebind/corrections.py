"""The corrections file: what a person decided. Applied again on every build, by page and position."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .book import Book, write_atomic
from .errors import RebindError

HEADER = ["page", "box", "action", "was", "now", "note"]
ACTIONS = {"text", "italic", "label", "join", "split", "hyphen", "metadata", "accept"}
LABELS = {
    "body",
    "chapter_heading",
    "section_heading",
    "sub_heading",
    "heading_continued",
    "quote",
    "verse",
    "epigraph",
    "attribution",
    "inscription",
    "ending",
    "caption",
    "ornament",
    "printer_line",
    "running_head",
    "page_number",
    "signature_mark",
    "catchword",
    "footnote",
    "entry",
    "margin",
    "table",
    "remove",
}


@dataclass
class Correction:
    page: int | None
    box: list[int] | None
    action: str
    was: str = ""
    now: str = ""
    note: str = ""

    def row(self) -> str:
        cells = [
            str(self.page) if self.page else "-",
            ",".join(map(str, self.box)) if self.box else "-",
            self.action,
            self.was or "-",
            self.now or "-",
            self.note,
        ]
        return "\t".join(c.replace("\t", " ").replace("\n", " ") for c in cells)

    @property
    def target(self) -> tuple:
        return (self.page, tuple(self.box or ()), self.action, self.was if self.action in ("metadata", "accept") else "")


def check(c: Correction, pages: int) -> Correction:
    if c.action not in ACTIONS:
        raise RebindError(f"Unknown correction '{c.action}'. Use one of: {', '.join(sorted(ACTIONS))}.")
    if c.action not in ("metadata", "accept") and not (c.page and 1 <= c.page <= pages):
        raise RebindError("The correction needs the number of a page in this book.")
    if c.action in ("text", "italic", "label", "hyphen") and not c.box:
        raise RebindError(f"A '{c.action}' correction needs a box.")
    if c.box is not None and (len(c.box) != 4 or c.box[2] <= c.box[0] or c.box[3] <= c.box[1]):
        raise RebindError("A box is four numbers: left, top, right, bottom.")
    if c.action == "label" and c.now not in LABELS:
        raise RebindError(f"Unknown label '{c.now}'. Use one of: {', '.join(sorted(LABELS))}.")
    if c.action == "hyphen" and c.now not in ("join", "keep"):
        raise RebindError("A hyphen correction says 'join' or 'keep'.")
    if c.action == "italic" and c.now not in ("yes", "no"):
        raise RebindError("An italic correction says 'yes' or 'no'.")
    return c


def load(book: Book) -> list[Correction]:
    p = book.path("corrections.tsv")
    if not p.exists():
        return []
    out = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
        if not line.strip() or line.startswith("#") or line.split("\t")[0] == "page":
            continue
        cells = [c.strip() for c in line.split("\t")] + [""] * 6
        try:
            box = [int(x) for x in cells[1].split(",")] if cells[1] not in ("-", "") else None
            page = int(cells[0]) if cells[0] not in ("-", "") else None
        except ValueError as e:
            raise RebindError(f"corrections.tsv, line {i + 1}: the page or box is not a number.") from e
        c = Correction(page, box, cells[2], "" if cells[3] == "-" else cells[3], "" if cells[4] == "-" else cells[4], cells[5])
        try:
            out.append(check(c, 10**6))
        except RebindError as e:
            raise RebindError(f"corrections.tsv, line {i + 1}: {e.message}") from e
    return out


def save(book: Book, rows: list[Correction]) -> None:
    write_atomic(book.path("corrections.tsv"), "\n".join(["\t".join(HEADER), *(r.row() for r in rows)]) + "\n")


def add(book: Book, new: Correction) -> Correction:
    """A later decision about the same place replaces the earlier one."""
    check(new, len(book.pages))
    save(book, [c for c in load(book) if c.target != new.target] + [new])
    return new


def remove(book: Book, index: int) -> Correction:
    rows = load(book)
    if not 1 <= index <= len(rows):
        raise RebindError("There is no correction with that number.")
    gone = rows.pop(index - 1)
    save(book, rows)
    return gone


def as_dicts(book: Book) -> list[dict]:
    return [{"number": i + 1, **asdict(c)} for i, c in enumerate(load(book))]


def overlap(a: list[int], b: list[int]) -> float:
    """How much of the smaller box is inside the other."""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    return w * h / max(1, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))
