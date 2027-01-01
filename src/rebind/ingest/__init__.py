"""Stage 1: take a book in, from any supported source, and leave numbered page images in its folder."""

from __future__ import annotations

import collections
import concurrent.futures as cf
import io
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit

from ..book import Book, digest, write_atomic
from ..context import Context
from ..errors import FileUnreadable, SourceNotSupported, TooLarge
from . import archive, iiif, images
from . import pdf as pdfs
from .net import Fetcher

LANGUAGES = {
    "eng": "en",
    "english": "en",
    "lat": "la",
    "latin": "la",
    "fre": "fr",
    "fra": "fr",
    "french": "fr",
    "ger": "de",
    "deu": "de",
    "german": "de",
    "ita": "it",
    "italian": "it",
    "spa": "es",
    "spanish": "es",
    "gre": "el",
    "grc": "grc",
    "dut": "nl",
    "nld": "nl",
}
REFUSED = {
    "books.google": "Google Books",
    "hathitrust.org": "HathiTrust",
    "gallica.bnf.fr": "Gallica",
    "e-rara.ch": "e-rara",
    "bl.uk": "the British Library",
    "amazon.": "Amazon",
}
MAX_PAGES = 2000


def kind_of(ref: str) -> tuple[str, str]:
    """What a reference is: ('archive', id), ('iiif', url), ('pdf-link', url), ('file', path) or ('folder', path)."""
    u = urlsplit(ref)
    if u.scheme in ("http", "https"):
        host = u.hostname or ""
        for part, name in REFUSED.items():
            if host == part or host.endswith("." + part) or (part.endswith(".") or part.startswith("books.")) and part in host:
                raise SourceNotSupported(
                    f"Rebind does not fetch from {name}. Download the PDF yourself and give Rebind the file."
                )
        if ident := archive.identifier(ref):
            return "archive", ident
        if url := iiif.manifest_url(ref):
            return "iiif", url
        return "pdf-link", ref
    if u.scheme and len(u.scheme) > 1:
        raise SourceNotSupported("Only http and https links can be fetched.")
    p = Path(ref).expanduser()
    if p.is_dir():
        return "folder", str(p.resolve())
    if p.is_file():
        return "file", str(p.resolve())
    if ident := archive.identifier(ref):
        return "archive", ident
    raise SourceNotSupported(f"There is no file, folder or Archive item called {ref}.")


def language(code: str) -> str:
    c = code.strip().lower()
    return LANGUAGES.get(c, c if re.fullmatch(r"[a-z]{2,3}", c) else "en")


def set_details(book: Book, found: dict, source: str) -> None:
    for k, v in found.items():
        v = re.sub(r"(?<=[Ee]sq);$", ".", v.strip()).rstrip(" ;:,") if isinstance(v, str) else v
        if v and not book.details.get("confirmed"):
            book.details[k] = language(v) if k == "language" else v
    if any(found.values()) and source not in book.details["from"]:
        book.details["from"].append(source)


def collect(book: Book, ctx: Context, fetch: Fetcher | None = None) -> None:
    src = book.config["source"]
    key = digest("collect", 2, src["type"], src["ref"])
    if book.done("collect", key):
        return
    fetch = fetch or Fetcher()
    shutil.rmtree(book.path("pages"), ignore_errors=True)
    pages: list[dict] = []
    with cf.ThreadPoolExecutor(6) as pool:
        waiting: collections.deque[cf.Future] = collections.deque()

        def add(source, **extra) -> None:
            """Number a page image now and convert it on another thread."""
            ctx.check_cancelled()
            n, count = len(pages) + 1, images.frames(source)
            for i in range(count):
                pages.append({"n": n + i, "width": 0, "height": 0, **extra})
            if len(pages) > MAX_PAGES:
                raise TooLarge(f"The book has more than {MAX_PAGES} pages.")
            waiting.append(pool.submit(convert, book, source, n, pages[n - 1 : n - 1 + count]))
            while len(waiting) > 12 or waiting and waiting[0].done():
                waiting.popleft().result()

        gather(book, ctx, fetch, add, pages)
        for job in waiting:
            job.result()
        if src["type"] == "archive":
            archive_text(book, ctx, fetch, src["ref"], pages)
    if not pages:
        raise FileUnreadable("No page images were found.")
    book.save_pages(pages)
    book.save()
    ctx.progress("collect", len(pages), len(pages))
    book.mark("collect", key, pages=len(pages))


def convert(book: Book, source, n: int, entries: list[dict]) -> None:
    for i, size in enumerate(images.save_page(source, book.image(n))):
        if i:
            book.image(n).with_name(f"{n:04d}-{i:04d}.jpg").replace(book.image(n + i))
        entries[i].update(width=size[0], height=size[1])


def gather(book: Book, ctx: Context, fetch: Fetcher, add, pages: list[dict]) -> None:
    """Hand every page image of the source to add(), in order."""
    src = book.config["source"]
    kind, ref = src["type"], src["ref"]
    if kind == "archive":
        _archive(book, ctx, fetch, ref, add, pages)
    elif kind == "iiif":
        m = iiif.parse(json.loads(fetch.get(ref)))
        src["rights"] = m["rights"]
        md = m["metadata"]
        set_details(
            book,
            {
                "title": m["title"],
                "author": md.get("author") or md.get("creator") or md.get("contributor") or "",
                "year": (re.search(r"\b1[4-9]\d\d\b", md.get("date", "") + md.get("published", "")) or [""])[0],
            },
            "catalogue",
        )
        if len(m["pages"]) > MAX_PAGES:
            raise TooLarge(f"The book has more than {MAX_PAGES} pages.")
        for i, p in enumerate(m["pages"]):
            kept = book.path("source", "iiif", f"{i + 1:04d}")  # fetched once, however often the book is started again
            if not kept.exists():
                ctx.check_cancelled()
                write_atomic(kept, iiif.page_image(fetch, p))
            add(kept, library_label=p["label"])
            ctx.progress("collect", i + 1, len(m["pages"]))
    else:
        path = Path(ref)
        if kind == "pdf-link":
            path = book.path("source", "book.pdf")
            if not path.exists():
                fetch.download(ref, path, max_bytes=1 << 30, check=ctx.check_cancelled)
            head = path.read_bytes()[:1024]
            if b"%PDF-" not in head:
                path.unlink()
                raise SourceNotSupported(
                    "That link is a web page, not a PDF. Download the book as a PDF and give Rebind the file."
                    if b"<" in head
                    else "That link is not a PDF."
                )
        _local(book, ctx, path, add, pages)


def _local(book: Book, ctx: Context, path: Path, add, pages: list[dict]) -> None:
    suffix = path.suffix.lower()
    if path.is_dir():
        found = list(images.folder_images(path))
        for i, (name, get) in enumerate(found):
            add(get(), name=name)
            ctx.progress("collect", i + 1, len(found))
    elif suffix in (".zip", ".cbz"):
        for name, get in images.zip_images(path):
            add(get(), name=name)
            ctx.progress("collect", len(pages), len(pages) + 1)
    elif suffix in images.SUFFIXES:
        add(path, name=path.name)
    else:
        _pdf(book, ctx, path, add, pages)


def _pdf(book: Book, ctx: Context, path: Path, add, pages: list[dict]) -> None:
    doc = pdfs.open_pdf(path)
    try:
        meta = doc.get_metadata_dict()
        title = meta.get("Title", "")
        if title and not re.search(r"\.(pdf|docx?|indd|tif)$|untitled|microsoft", title, re.I):
            set_details(book, {"title": title, "author": meta.get("Author", "")}, "file")
        for i in range(len(doc)):
            page = doc[i]
            scale, scanned = pdfs.scan_scale(page)
            buf = io.BytesIO()
            page.render(scale=scale).to_pil().save(buf, "PNG", compress_level=1)
            buf.seek(0)
            n = len(pages) + 1
            lines = [] if scanned else pdfs.text_lines(page, scale)
            born = not scanned and sum(len(x["words"]) for x in lines) > 20
            add(buf, name=f"page {i + 1}", **({"digital": True} if born else {}))
            if born:
                book.save_reading("digital", n, {"engine": "pdf-text", "model": "", "lines": lines})
            page.close()
            ctx.progress("collect", i + 1, len(doc))
    finally:
        doc.close()


def _archive(book: Book, ctx: Context, fetch: Fetcher, ident: str, add, pages: list[dict]) -> None:
    meta = archive.item(fetch, ident)
    book.write_json({"metadata": meta["metadata"], "files": [f["name"] for f in meta["files"]]}, "source", "metadata.json")
    src = book.config["source"]
    src["url"], src["rights"] = f"https://archive.org/details/{ident}", archive.first(meta["metadata"].get("licenseurl"))
    set_details(book, archive.details(meta), "catalogue")
    name = archive.choose_images(meta)
    if not name:
        raise SourceNotSupported("The Archive offers no page images or PDF for this item.")
    local = book.path("source", "images" + Path(name).suffix.lower())
    if not local.exists():
        book.event("note", text=f"Downloading {name} from the Internet Archive")
        fetch.download(
            archive.file_url(ident, name),
            local,
            progress=lambda d, t: ctx.progress("download", d >> 20, max(t >> 20, 1)),
            check=ctx.check_cancelled,
        )
    files = {f["name"] for f in meta["files"]}
    scandata = b""
    for n in (f"{ident}_scandata.xml", "scandata.xml"):
        if n in files:
            scandata = fetch.get(archive.file_url(ident, n))
            break
    skip = archive.skipped_leaves(scandata) if scandata else set()
    numbers = archive.printed_numbers(scandata) if scandata else {}
    if local.suffix == ".pdf":
        _local(book, ctx, local, add, pages)
    else:
        for i, (fname, get) in enumerate(images.zip_images(local)):
            if i not in skip:
                add(get(), name=Path(fname).name, **({"printed": numbers[i]} if i in numbers else {}))
                ctx.progress("collect", len(pages), len(pages) + 1)


def archive_text(book: Book, ctx: Context, fetch: Fetcher, ident: str, pages: list[dict]) -> None:
    """The Archive's own text is a good second reading when ABBYY made it, and a poor one otherwise."""
    meta = book.read_json("source", "metadata.json")
    files = set(meta["files"])
    if "abbyy" in archive.first(meta["metadata"].get("ocr")).lower() and f"{ident}_djvu.xml" in files:
        xml = fetch.download(archive.file_url(ident, f"{ident}_djvu.xml"), book.path("source", "text.xml"), max_bytes=256 << 20)
        theirs = archive.text_with_boxes(xml)
        if len(theirs) == len(pages):
            for p, t in zip(pages, theirs, strict=True):
                sx, sy = p["width"] / max(1, t["width"]), p["height"] / max(1, t["height"])
                for j, ln in enumerate(t["lines"]):
                    for w in ln["words"]:
                        b = w["box"]
                        w["box"] = [round(b[0] * sx), round(b[1] * sy), round(b[2] * sx), round(b[3] * sy)]
                    ln["id"] = f"l{j:03d}"
                    ln["box"] = union([w["box"] for w in ln["words"]])
                book.save_reading("archive", p["n"], {"engine": "archive", "model": "abbyy", "lines": t["lines"]})
        else:
            book.event("note", text=f"The Archive's text has {len(theirs)} pages and the scan {len(pages)}, so it is not used.")


def union(boxes: list[list[int]]) -> list[int]:
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
