"""The Internet Archive: one item, fetched politely and once."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import quote, urlsplit

from lxml import etree

from ..errors import FileProtected, SourceNotSupported
from .net import Fetcher

ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,99}$")


def identifier(ref: str) -> str | None:
    """The item's identifier from a link or from the bare identifier."""
    u = urlsplit(ref)
    if u.scheme:
        if (u.hostname or "").removeprefix("www.") != "archive.org":
            return None
        m = re.match(r"^/(?:details|download|stream|embed)/([^/?#]+)", u.path)
        return m.group(1) if m and ID.match(m.group(1)) else None
    return ref if ID.match(ref) and "/" not in ref else None


def item(fetch: Fetcher, ident: str) -> dict:
    meta = json.loads(fetch.get(f"https://archive.org/metadata/{ident}"))
    if not meta.get("metadata"):
        raise SourceNotSupported(f"The Internet Archive has no item called {ident}.")
    m = meta["metadata"]
    if str(m.get("access-restricted-item", "")).lower() == "true" or "inlibrary" in str(m.get("collection", "")):
        raise FileProtected("The Archive only lends this book; it is not free to download.")
    if m.get("mediatype") != "texts":
        raise SourceNotSupported("That Archive item is not a book.")
    return meta


def first(v) -> str:
    return str(v[0] if isinstance(v, list) and v else v or "")


def details(meta: dict) -> dict:
    """What the catalogue says. The title page has the last word."""
    m = meta["metadata"]
    creators = m.get("creator") or []
    author = first(creators)
    author = re.sub(r"\s*\([^)]*\)", "", re.sub(r",?\s*\d{3,4}\??\s*-\s*(\d{3,4}\??)?\.?$", "", author)).strip(" ,")
    if author.count(",") == 1:
        last, given = (x.strip() for x in author.split(","))
        author = f"{given} {last}"
    publisher, place = first(m.get("publisher")), ""
    if " : " in publisher or re.match(r"^[^:]+:\s", publisher):
        place, publisher = (x.strip(" []") for x in publisher.split(":", 1))
    publisher = re.sub(r"^(printed\s+)?(by|for)\s+", "", publisher.strip(" :;,[]"), flags=re.I)
    publisher = re.sub(r"^printed (by|for) ", "", publisher, flags=re.I).replace("...", "").strip(" ,;:")
    title, sub = first(m.get("title")).strip(" /"), ""
    head, colon, rest = re.sub(r"(\s*:\s*)+", " : ", title).partition(" : ")
    if colon and len(head) > 5:
        title, sub = head.strip(), rest.strip(" /")
    year = re.search(r"\b1[4-9]\d\d\b|\b20\d\d\b", first(m.get("date") or m.get("year")))
    return {
        "title": title,
        "subtitle": sub,
        "author": author,
        "publisher": publisher,
        "place": place,
        "year": year.group(0) if year else "",
        "language": first(m.get("language")) or "eng",
    }


def choose_images(meta: dict) -> str | None:
    names = {f["name"]: int(f.get("size") or 0) for f in meta["files"] if f.get("private") != "true"}
    for ending in ("_jp2.zip", "_tif.zip", "_jpg.zip", "_images.zip"):
        for n in names:
            if n.endswith(ending) and "_raw" not in n and "_orig" not in n and "bitonal" not in n:
                return n
    pdfs = sorted((n for n in names if n.lower().endswith(".pdf")), key=lambda n: (n.endswith("_bw.pdf"), -names[n]))
    return pdfs[0] if pdfs else None


def file_url(ident: str, name: str) -> str:
    return f"https://archive.org/download/{ident}/{quote(name)}"


def skipped_leaves(scandata: bytes) -> set[int]:
    """Positions (from 0) of leaves the Archive itself leaves out: colour cards, retakes, covers of the scanner."""
    out = set()
    root = etree.fromstring(scandata, etree.XMLParser(resolve_entities=False, no_network=True))
    for i, p in enumerate(root.iter("{*}page")):
        if (p.findtext("{*}addToAccessFormats") or "true").lower() == "false" or p.findtext("{*}pageType") in (
            "Delete",
            "Color Card",
        ):
            out.add(i)
    return out


def printed_numbers(scandata: bytes) -> dict[int, str]:
    root = etree.fromstring(scandata, etree.XMLParser(resolve_entities=False, no_network=True))
    return {i: t for i, p in enumerate(root.iter("{*}page")) if (t := (p.findtext("{*}pageNumber") or "").strip())}


def text_with_boxes(path: Path) -> list[dict]:
    """The Archive's own reading, one entry a page: size and lines with word boxes, from the DjVu XML file."""
    pages = []
    for _, obj in etree.iterparse(str(path), tag="OBJECT", resolve_entities=False, no_network=True, load_dtd=False, recover=True):
        lines = []
        for ln in obj.iter("LINE"):
            words = []
            for w in ln.iter("WORD"):
                c = [int(float(x)) for x in (w.get("coords") or "").split(",")[:4]]
                text = "".join(w.itertext()).strip()
                if len(c) == 4 and text:
                    words.append(
                        {
                            "text": text,
                            "box": [c[0], min(c[1], c[3]), c[2], max(c[1], c[3])],
                            "conf": float(w.get("x-confidence") or 0) / 100,
                        }
                    )
            if words:
                lines.append({"words": words})
        pages.append({"width": int(obj.get("width") or 0), "height": int(obj.get("height") or 0), "lines": lines})
        obj.clear()
    return pages
