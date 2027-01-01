"""The shelf: where books live, how they get their names, and what state each is in."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from . import settings
from .book import Book, digest
from .errors import RebindError
from .ingest import kind_of
from .read import NOT_READ, in_scope

ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,99}$")
# dollars a page: low and high, from seven real books (docs/PLAN.md). Crowded columns and old type cost up to 0.03
PER_PAGE = {"standard": (0.003, 0.011), "careful": (0.02, 0.05), "offline": (0.0, 0.0)}


class NoSuchBook(RebindError):
    code = "not_found"


def name_for(kind: str, ref: str) -> str:
    if kind == "archive":
        base = ref
    elif kind in ("file", "folder"):
        base = Path(ref).stem
    else:
        u = urlsplit(ref)
        base = f"{(u.hostname or '').removeprefix('www.')}-{digest(ref)[:8]}"
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", base).strip("-")[:60] or "book"


def create(ref: str, work: Path | None = None, *, reuse: bool = False) -> Book:
    """A new book for a link, a path or an Archive identifier. Nothing is fetched yet."""
    kind, ref = kind_of(ref)
    work = work or settings.WORK
    base = name_for(kind, ref)
    for i in range(1, 1000):
        root = work / (base if i == 1 else f"{base}-{i}")
        if (root / "book.toml").exists():
            book = Book(root)
            if reuse and book.config["source"]["ref"] == ref:
                return book
            continue
        try:
            root.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            continue
        book = Book.create(root)
        book.config["source"].update(type=kind, ref=ref, name=Path(ref).name if kind in ("file", "folder") else "")
        book.save()
        return book
    raise RebindError("There are too many books with that name.")


def upload_folder(name: str, work: Path | None = None) -> Path:
    """A new folder for a file that is being sent, named after the file."""
    base = name_for("file", name)
    for i in range(1, 1000):
        root = (work or settings.WORK) / (base if i == 1 else f"{base}-{i}")
        try:
            root.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            continue
        (root / "source").mkdir()
        return root
    raise RebindError("There are too many books with that name.")


def find(ident: str, work: Path | None = None) -> Book:
    root = (work or settings.WORK) / ident
    if not ID.match(ident) or not (root / "book.toml").exists():
        raise NoSuchBook(f"There is no book called {ident}.")
    return Book(root)


def all_books(work: Path | None = None) -> list[Book]:
    work = work or settings.WORK
    roots = [p.parent for p in work.glob("*/book.toml") if ID.match(p.parent.name)] if work.exists() else []
    return [
        Book(r)
        for r in sorted(
            roots,
            key=lambda r: (
                -(r / "book.toml").stat().st_birthtime
                if hasattr((r / "book.toml").stat(), "st_birthtime")
                else -(r / "book.toml").stat().st_mtime
            ),
        )
    ]


def estimate(book: Book, quality: str | None = None) -> list[float]:
    n = sum(p.get("kind") not in NOT_READ for p in in_scope(book))
    low, high = PER_PAGE[quality or book.settings["quality"]]
    return [round(n * low, 2), round(n * high + (0.1 if high else 0), 2)]


def stages(book: Book) -> list[dict]:
    """How far each stage is, from what is on disk and the last progress seen."""
    last: dict[str, dict] = {}
    for e in book.events():
        if e["kind"] == "progress":
            last[e["stage"]] = e
        elif e["kind"] == "stage" and e["stage"] in ("collect", "prepare"):
            last = {}
    out, built = [], bool(book.read_json("stages", "build.json"))
    for name in ("collect", "prepare", "read", "check", "settle", "label", "build"):
        e = last.get(name)
        marked = (book.path("stages", f"{name}.json")).exists()
        state = "done" if marked or (e and e["done"] >= e["total"]) or built else "running" if e else "waiting"
        out.append({"name": name, "state": state, **({"done": e["done"], "total": e["total"]} if e else {})})
    return out
