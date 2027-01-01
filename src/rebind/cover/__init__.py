"""The cover: set in type by default, or the scan's own title page or binding."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path

from PIL import Image, ImageOps

from ..book import Book
from ..structure.typography import title_case
from .colours import PAIRS

HERE = Path(__file__).parent
SIZE = (1600, 2560)


def short_title(title: str, limit: int = 70) -> tuple[str, str]:
    """A long old title, cut at a natural break. The rest becomes the subtitle when it is short enough to be one."""
    title = re.sub(r"\s+", " ", title).strip(" .,;:/")
    for mark in (": ", "; ", ". ", ", or ", ", or, ", " : "):
        head, found, rest = title.partition(mark)
        if found and 3 < len(head) <= limit and not re.search(r"\b(St|Mr|Mrs|Dr|Rev|Vol|[A-Z])$", head):
            rest = rest.strip(" .,")
            return head.strip(" ,"), rest if mark in (": ", " : ") and len(rest) < 90 else ""
    if len(title) <= limit:
        return title, ""
    for word in (" from ", " with ", " containing ", " being ", " in which ", " translated ", ", "):
        head, found, _ = title.partition(word)
        if found and 8 < len(head) <= limit:
            return head.strip(" ,"), ""
    words, out = title.split(), ""
    for w in words:
        if len(out) + len(w) > limit - 1:
            break
        out = f"{out} {w}".strip()
    return out.rstrip(" ,;:") + "…", ""


def words_on_cover(book: Book, details: dict | None = None) -> dict:
    d = details or book.details
    title, sub = short_title(book.config["cover"].get("title_cover") or d["title"] or "Untitled")
    if title.isupper():
        title = title_case(title)
    subtitle = next((x for x in (d.get("subtitle"), sub) if x and len(x) < 110), "")
    return {
        "title": title,
        "subtitle": subtitle,
        "author": d.get("author", ""),
        "foot": str(d.get("year") or ""),
        "lang": str(d.get("language") or "en")[:2],
    }


def draw(book: Book, details: dict | None = None) -> bytes:
    """The cover as JPEG bytes."""
    c = book.config["cover"]
    if c["style"] in ("page", "title_page", "binding"):
        n = int(c.get("page") or 0)
        if not n:
            want = "title" if c["style"] != "binding" else "cover"
            n = next((p["n"] for p in book.pages if p.get("kind") == want), 0)
        if n and book.image(n).exists():
            return from_page(book.image(n))
        book.event("note", text="The cover page asked for was not found in the scan, so a type cover was made.")
    import typst

    words = words_on_cover(book, details)
    seed = sum(ord(x) * (i + 1) for i, x in enumerate(words["title"] + words["author"]))
    paper, ink, accent = PAIRS.get(c.get("colour") or "", None) or list(PAIRS.values())[seed % len(PAIRS)]
    data = {**words, "paper": paper, "ink": ink, "accent": accent}
    for attempt in ({}, {"subtitle": ""}, {"subtitle": "", "title": short_title(words["title"], 40)[0]}):
        try:
            png = typst.compile(
                HERE / "cover.typ",
                format="png",
                ppi=72,
                font_paths=[HERE / "fonts"],
                ignore_system_fonts=True,
                sys_inputs={"d": json.dumps({**data, **attempt}, ensure_ascii=False)},
            )
            break
        except typst.TypstError as e:
            if "does not fit" not in str(e):
                raise
    else:
        raise ValueError("The title does not fit on a cover. Set title_cover in book.toml.")
    with Image.open(io.BytesIO(png)) as im:
        return jpeg(im.convert("RGB"))


def from_page(path: Path) -> bytes:
    """A page of the scan on a cover-shaped ground of its own paper colour."""
    with Image.open(path) as im:
        page = im.convert("RGB")
    edge = page.resize((9, 9), Image.Resampling.BOX).getpixel((4, 0))
    fitted = ImageOps.contain(page, SIZE, Image.Resampling.LANCZOS)
    ground = Image.new("RGB", SIZE, edge)
    ground.paste(fitted, ((SIZE[0] - fitted.width) // 2, (SIZE[1] - fitted.height) // 2))
    return jpeg(ground)


def jpeg(im: Image.Image) -> bytes:
    out = io.BytesIO()
    im.save(out, "JPEG", quality=90, optimize=True)
    return out.getvalue()
