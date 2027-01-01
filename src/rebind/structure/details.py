"""What the title page and the back of it say, read from their settled text: the translator and the year."""

from __future__ import annotations

import json
import re

from ..book import Book, digest
from ..context import Context
from ..engines import claude
from ..errors import CapReached, ProviderCredit, ProviderDown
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


WHO = (
    "Below is the text of the first pages of a printed book. A library lists its author as “{author}”, which may be the translator "
    "or editor. Who wrote the work itself, who translated it, and who edited it? Give each name as it is usually written, without "
    "titles such as Rev. or Saint unless it is part of how the person is known. If a council, church or society issued "
    "the work, give that body as the author. Give an empty string for anything these pages do not show. Do not use what you know from elsewhere.\n\n{text}"
)


def who_wrote(book: Book, ctx: Context) -> None:
    """Library catalogues often give the translator as the author. The book's own first pages say who is who."""
    d = book.details
    if ctx.free or d.get("confirmed") or not d.get("author") or d.get("translator") or d.get("editor"):
        return
    rows: list[str] = []
    for p in in_scope(book):
        t = book.read_json("text", f"{p['n']:04d}.json")
        if t and p["kind"] in ("title", "imprint", "text"):
            rows += [" ".join(x["t"] for x in ln["tokens"] if "t" in x) for ln in t["lines"]]
        if sum(len(r.split()) for r in rows) > 1500:
            break
    text = "\n".join(rows)
    ident = digest("who", WHO, d["author"], text)
    said = book.read_json("labels", "who.json", default={}) or {}
    if said.get("key") != ident:
        names = ("author", "translator", "editor")
        shape = claude.schema({k: {"type": "string"} for k in names})
        content = [{"type": "text", "text": WHO.format(author=d["author"], text=text)}]
        try:
            r = claude.ask(ctx, claude.SONNET, content, "who wrote it", max_tokens=3000, effort="low", hold=0.03, fmt=shape)
            said = {"key": ident, **(json.loads(r.text) if r.whole else {})}
        except (CapReached, ProviderCredit, ProviderDown, json.JSONDecodeError):
            return
        book.write_json(said, "labels", "who.json")
    settle_names(book, said, text)


def settle_names(book: Book, said: dict, text: str) -> None:
    """Use the answer only where the listed author turns out to be the translator or editor, and every name is in the book."""
    last = lambda name: re.sub(r"\W", "", name.split()[-1]).lower() if name.split() else ""  # noqa: E731
    listed, pages = last(book.details["author"]), re.sub(r"\W", "", text).lower()
    role = next((k for k in ("translator", "editor") if last(said.get(k, "")) == listed), None)
    author = said.get("author", "").strip()
    if not role or not author or last(author) == listed or last(author) not in pages:
        return
    book.details[role], book.details["author"] = book.details["author"], author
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
