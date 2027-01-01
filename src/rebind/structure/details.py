"""What the title page and the back of it say, read from their settled text: the translator and the year."""

from __future__ import annotations

import re

from ..book import Book
from ..ingest import set_details
from ..read import in_scope
from ..structure.typography import title_case

NAME = re.compile(r"(?:[A-Z][\w.’'-]*\s+){1,5}[A-Z][\w.’'-]+")


def complete(book: Book) -> None:
    """Fill what the first look at the title page left empty. Nothing that is known already is changed."""
    found: dict[str, str] = {}
    for p in in_scope(book):
        if p["kind"] not in ("title", "imprint"):
            continue
        t = book.read_json("text", f"{p['n']:04d}.json") or {"lines": []}
        rows = [" ".join(x["t"] for x in ln["tokens"] if "t" in x).strip() for ln in t["lines"]]
        if p["kind"] == "title" and not book.details.get("translator") and "translator" not in found:
            name = translator(rows)
            if name:
                found["translator"] = name
        if not book.details.get("year") and "year" not in found:
            years = [y for r in rows for y in re.findall(r"(?i)copyright\D{0,12}(1[5-9]\d\d|20\d\d)", r)]
            if years:
                found["year"] = max(years)
    if found:
        set_details(book, found, "title page")
        book.save()


def translator(rows: list[str]) -> str:
    """'Translated from the Latin by / JOHN Q. SMITH'"""
    at = next((i for i, r in enumerate(rows) if re.match(r"(?i)(newly |now )?(translated|englished)\b", r)), None)
    if at is None:
        return ""
    for i in range(at, min(at + 4, len(rows))):
        m = re.search(r"(?i)\bby\b\s*(.*)$", rows[i])
        if m:
            name = (m.group(1) or (rows[i + 1] if i + 1 < len(rows) else "")).strip(" .,;:")
            return (title_case(name) if name.isupper() else name) if NAME.fullmatch(name) else ""
    return ""
