"""The stages in order. Everything that costs money is in run(); build() is free and can be repeated at will."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from .book import Book, digest, write_atomic
from .context import Context
from .cover import draw
from .epub import check
from .epub.write import Writer
from .errors import DetailsNotConfirmed
from .ingest import collect
from .proof import proof
from .read import prepare, read
from .reconcile.settle import settle
from .report import data, page
from .structure.assemble import assemble
from .structure.details import complete, who_wrote
from .structure.label import label

STAGES = ("collect", "prepare", "read", "settle", "label", "proof", "build")


def slug(details: dict) -> str:
    text = " ".join(x for x in (details.get("title", ""), details.get("author", "")) if x) or "book"
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:80].strip("-") or "book"


def run(book: Book, ctx: Context) -> dict:
    """From a source to a finished book. Each stage picks up where it stopped."""
    for name, stage in (
        ("collect", collect),
        ("prepare", prepare),
        ("read", read),
        ("settle", settle),
        ("label", label),
    ):
        ctx.check_cancelled()
        book.event("stage", stage=name)
        stage(book, ctx)
    who_wrote(book, ctx)
    book.event("stage", stage="proof")
    if proof(book, ctx):  # a page taken for a picture has text on it: read it, then check it
        for stage in (read, settle, label, proof):
            stage(book, ctx)
    return build(book, ctx)


def build(book: Book, ctx: Context) -> dict:
    """Assemble, make the cover, write the EPUB, check it, and write the report. Uses only what is on disk."""
    ctx.check_cancelled()
    book.event("stage", stage="build")
    complete(book)
    a = assemble(book)
    if not a.details.get("title"):
        raise DetailsNotConfirmed("The book has no title. Give it one before building.")
    items = data.review_items(a)
    cover = draw(book, a.details)
    write_atomic(book.path("cover", "cover.jpg"), cover)
    doubts = sum(i["kind"] in ("word", "missing", "unsupported", "garbled") for i in items)
    out = book.path("out")
    name = slug(a.details)
    for old in out.glob("*") if out.exists() else []:
        if (
            old.is_file()
            and old.name.startswith(name) is False
            or old.suffix in (".azw3",)
            or ".kepub" in old.name
            or ".kindle" in old.name
        ):
            old.unlink()
    epub = Writer(book, a.result, cover, doubts).write(out / f"{name}.epub")
    checks = check.validate(epub)
    r = data.make(a, checks, {"epub": epub.name})
    book.write_json(r, "out", "report.json")
    write_atomic(out / "report.html", page.html(book, r))
    check.must_pass(checks)
    book.mark("build", digest("build", r["words"], len(items)), epub=epub.name, review=len(items))
    book.event("built", epub=epub.name, review=len(items), words=r["words"]["total"], spent_usd=book.spent())
    return r


def export(book: Book, fmt: str) -> Path:
    """A Kindle or Kobo copy of the finished book. Kindle shows the cover itself, so the cover page is left out."""
    built = book.read_json("stages", "build.json")
    if not built:
        raise DetailsNotConfirmed("Build the book first.")
    epub = book.path("out", built["epub"])
    if fmt == "kobo":
        return check.convert(epub, fmt)
    bare = epub.with_name(epub.stem + ".kindle.epub")
    Writer(
        book, json.loads(book.path("book.json").read_text(encoding="utf-8")), book.path("cover", "cover.jpg").read_bytes(), 0
    ).write(bare, separate_cover=False)
    try:
        return check.convert(bare, fmt)
    finally:
        bare.unlink(missing_ok=True)
