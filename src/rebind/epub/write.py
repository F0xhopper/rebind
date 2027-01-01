"""Stage 7: the EPUB. Written here line by line, with zipfile and no EPUB library, so every byte is deliberate."""

from __future__ import annotations

import datetime as dt
import io
import re
import uuid
import zipfile
from html import escape
from pathlib import Path

from lxml import etree
from PIL import Image

from .. import __version__
from ..book import Book, write_atomic
from ..structure.typography import title_case

CSS = (Path(__file__).parent / "book.css").read_text(encoding="utf-8")
NS = uuid.UUID("6f0a7c1e-3f0b-5c55-9a0e-6c6a5c2b1d10")
ROLES = {
    "chapter": "doc-chapter",
    "preface": "doc-preface",
    "foreword": "doc-foreword",
    "introduction": "doc-introduction",
    "prologue": "doc-prologue",
    "epilogue": "doc-epilogue",
    "appendix": "doc-appendix",
    "bibliography": "doc-bibliography",
    "glossary": "doc-glossary",
    "afterword": "doc-afterword",
    "dedication": "doc-dedication",
    "epigraph": "doc-epigraph",
    "index": "doc-index",
}
FRONT = {"frontmatter", "preface", "foreword", "dedication", "epigraph"}
BACK = {"appendix", "bibliography", "glossary", "index", "afterword"}
NAMES = {"dedication": "Dedication", "epigraph": "Epigraph", "frontmatter": "Front Matter", "index": "Index", "chapter": "Text"}


def esc(s: str) -> str:
    return escape(s, quote=True)


def file_as(name: str) -> str:
    """'G. K. Chesterton' as 'Chesterton, G. K.'"""
    words = name.split()
    if (
        len(words) < 2
        or "," in name
        or re.search(r"\b(of|de|van|von|da|di)\b", name, re.I)
        and words[0][0].isupper()
        and len(words) == 3
        and words[1] == "of"
    ):
        return name
    cut = len(words) - 1
    while cut > 1 and words[cut - 1].lower() in ("de", "van", "von", "der", "du", "la", "le", "di", "da"):
        cut -= 1
    return f"{' '.join(words[cut:])}, {' '.join(words[:cut])}"


class Writer:
    def __init__(self, book: Book, result: dict, cover: bytes, lost: int):
        self.book, self.d, self.sections, self.cover = book, result["details"], result["sections"], cover
        for k in ("publisher", "place"):  # a library's 'no name' and 'no place'
            if re.fullmatch(r"\W*s\.?\s?[nl]\.?\W*", self.d.get(k) or "", re.I):
                self.d = {**self.d, k: ""}
        self.lang = self.d.get("language") or "en"
        self.files: dict[str, bytes] = {}
        self.manifest: list[tuple[str, str, str, str]] = []  # id, href, type, properties
        self.spine: list[str] = []
        self.toc: list[tuple[int, str, str]] = []  # level, text, href
        self.pages: list[tuple[str, str]] = []
        self.lost = lost
        self.figures = self.described = 0
        self.seen_pages: set[str] = set()

    # text

    def tokens(self, tokens: list[dict], where: str) -> str:
        out: list[str] = []
        italic = False
        for i, t in enumerate(tokens):
            if "page" in t:
                mark = self.page_mark(t, where)
                follows = next((x for x in tokens[i + 1 :] if "t" in x), None)
                if italic and not (follows and follows.get("i")):
                    out.append("</i>")
                    italic = False
                # the space goes before the mark, so that the mark touches the word its page starts with
                if follows and follows.get("sp") and any("t" in x for x in tokens[:i]):
                    out.append(" ")
                    follows["sp"] = False
                out.append(mark)
            elif "br" in t:
                out.append("</i></p><p>" if italic else "</p><p>")
                italic = False
            elif "note" in t:
                if italic:
                    out.append("</i>")
                    italic = False
                k = t["note"]
                out.append(
                    f'<a id="{where}-r{k}" href="#{where}-n{k}" class="noteref" epub:type="noteref" role="doc-noteref">{k}</a>'
                )
            elif "t" in t:
                space = " " if t.get("sp") else ""
                on = bool(t.get("i"))
                if italic and not on:
                    out.append("</i>")
                out.append(space)
                if on and not italic:
                    out.append("<i>")
                italic = on
                out.append(esc(t["t"]))
        if italic:
            out.append("</i>")
        return "".join(out)

    def page_mark(self, t: dict, where: str) -> str:
        label = t["page"]
        ident = f"p{re.sub(r'[^0-9a-z]', '', label)}"
        if ident in self.seen_pages:
            return ""
        self.seen_pages.add(ident)
        self.pages.append((label, f"{where}.xhtml#{ident}"))
        return (
            f'<span id="{ident}" class="pagebreak" epub:type="pagebreak" role="doc-pagebreak" aria-label="{esc(label)}"></span>'
        )

    def add(self, ident: str, href: str, kind: str, data: bytes | str, props: str = "", spine: bool = False) -> None:
        self.files[f"EPUB/{href}"] = data.encode("utf-8") if isinstance(data, str) else data
        self.manifest.append((ident, href, kind, props))
        if spine:
            self.spine.append(ident)

    def page(self, title: str, body: str, kind: str = "", lang: str | None = None) -> str:
        lang = lang or self.lang
        out = (
            f'<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" '
            f'xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}" xml:lang="{lang}">\n<head>\n<meta charset="utf-8"/>\n<title>{esc(title)}</title>\n'
            f'<link rel="stylesheet" type="text/css" href="book.css"/>\n</head>\n<body{f" epub:type={chr(34)}{kind}{chr(34)}" if kind else ""}>\n'
            f"{body}\n</body>\n</html>\n"
        )
        etree.fromstring(out.encode())  # never ship a page that is not well formed
        return out

    # parts

    def figure(self, b: dict, k: int, where: str) -> str:
        with Image.open(self.book.image(b["page"])) as im:
            im.load()
            if b.get("box"):
                x0, y0, x1, y1 = b["box"]
                im = im.crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)))
            else:  # a plate: without the edges of the scan
                im = im.crop((int(im.width * 0.02), int(im.height * 0.02), int(im.width * 0.98), int(im.height * 0.98)))
            if b.get("turn"):
                im = im.rotate(b["turn"], expand=True)
            im.thumbnail((1400, 2000), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im.convert("L" if im.mode == "L" else "RGB").save(buf, "JPEG", quality=82)
        name = f"images/{where}-{k:03d}.jpg"
        self.add(f"img-{where}-{k:03d}", name, "image/jpeg", buf.getvalue())
        self.figures += 1
        caption = b.get("caption", "")
        alt = (
            f"Table: {b['alt']}" if b.get("table") else f"Plate: {caption}" if caption else "Picture without a printed caption"
        )[:400].replace("\n", "; ")
        self.described += bool(b.get("table") or caption)
        mark = self.page_mark({"page": b["printed"]}, where) if b.get("printed") else ""
        share = b.get("share", 1.0)
        size = f' style="width: {max(35, round(100 * share))}%"' if share < 0.9 else ""
        return (
            f'<figure>{mark}<img src="{name}" alt="{esc(alt)}"{size}/>'
            + (f"<figcaption>{esc(caption).replace(chr(10), '<br/>')}</figcaption>" if caption else "")
            + "</figure>"
        )

    def section(self, s: dict) -> None:
        where, out = s["id"], []
        level1 = False
        named = s["title"]
        menu = f"{named}: {s['listed']}" if s.get("listed") else named
        first_entry = len(self.toc)
        said = [b["text"] for b in s["blocks"] if b["type"] == "heading"]
        for k, b in enumerate(s["blocks"]):
            kind = b["type"]
            if kind == "heading":
                n = b["level"]
                marks = "".join(self.page_mark(m, where) for m in b.get("marks", []))
                refs = self.tokens(b.get("refs", []), where)
                ident = f"{where}-h{k}"
                if b.get("number") and b.get("name"):
                    out.append(
                        f'<hgroup id="{ident}"><p class="number">{marks}{esc(b["number"])}</p><h{n + 1}>{esc(b["name"])}{refs}</h{n + 1}></hgroup>'
                    )
                else:
                    out.append(f'<h{n + 1} id="{ident}">{marks}{esc(b["text"])}{refs}</h{n + 1}>')
                if n == 1 and level1 and named.endswith(b["text"]):
                    continue
                if b["text"] and not (n > 2 and said.count(b["text"]) > 1):  # "Elected", under every year, leads nowhere
                    self.toc.append(
                        (
                            n,
                            menu if n == 1 and not level1 else b["text"],
                            f"{where}.xhtml" if n == 1 and not level1 else f"{where}.xhtml#{ident}",
                        )
                    )
                level1 = level1 or n == 1
            elif kind == "figure":
                out.append(self.figure(b, k, where))
            elif kind == "verse":
                rows = "".join(
                    f'<span class="line{f" in{v['step']}" if v.get("step") else ""}">{self.tokens(v["tokens"], where)}</span>'
                    for v in b["lines"]
                )
                out.append(f'<div class="verse"><p>{rows}</p></div>')
            elif kind in ("quote", "epigraph"):
                out.append(
                    f"<blockquote{' class=' + chr(34) + 'epigraph' + chr(34) if kind == 'epigraph' else ''}><p>{self.tokens(b['tokens'], where)}</p></blockquote>"
                )
            elif kind in ("attribution", "caption", "margin", "entry", "ending", "summary"):
                out.append(f'<p class="{kind}">{self.tokens(b["tokens"], where)}</p>')
            elif kind == "inscription":
                out.append(f'<p class="{kind}">{self.tokens(b["tokens"], where).replace("</p><p>", "<br/>")}</p>')
            else:
                after = k == 0 or s["blocks"][k - 1]["type"] in ("heading", "summary", "verse", "quote")
                body = self.tokens(b["tokens"], where)
                if body:
                    out.append(f'<p class="first">{body}</p>' if after else f"<p>{body}</p>")
        if s["type"] in NAMES and not level1:
            name = s["title"] or NAMES[s["type"]]
            if s["type"] == "index":
                out.insert(0, f"<h2>{esc(name)}</h2>")
            self.toc.insert(first_entry, (1, name, f"{where}.xhtml"))  # before the headings inside it
        for note in s["notes"]:
            k = note["number"]
            back = (
                f' <a href="#{where}-r{k}" class="backlink" role="doc-backlink" aria-label="Back to the text">↩</a>'
                if not note.get("alone")
                else ""
            )
            head = '<hr class="notes"/>' if note is s["notes"][0] else ""
            out.append(
                f'{head}<aside id="{where}-n{k}" class="footnote" epub:type="footnote" role="doc-footnote"><p><span class="n">{k}.</span> '
                f"{self.tokens(note['tokens'], where)}{back}</p></aside>"
            )
        role = ROLES.get(s["type"])
        label = f' aria-label="{esc(s["title"] or NAMES.get(s["type"], "Text"))}"' if role else ""
        attrs = f' epub:type="{s["type"]}"' if s["type"] != "frontmatter" else ""
        body = f"<section{attrs}{f' role={chr(34)}{role}{chr(34)}' if role else ''}{label}>\n" + "\n".join(out) + "\n</section>"
        matter = "frontmatter" if s["type"] in FRONT else "backmatter" if s["type"] in BACK else "bodymatter"
        s["matter"] = matter
        self.add(
            where,
            f"{where}.xhtml",
            "application/xhtml+xml",
            self.page(s["title"] or NAMES.get(s["type"], self.d["title"]), body, matter),
            spine=True,
        )

    def title_page(self) -> str:
        d = self.d
        rows = [f'<h1 class="title">{esc(self.title)}</h1>']
        if d.get("subtitle"):
            rows.append(f'<p class="subtitle">{esc(d["subtitle"])}</p>')
        if d.get("author"):
            rows.append(f'<p class="author">{esc(d["author"])}</p>')
        rows += [
            f'<p class="by">{what} {esc(d[k])}</p>'
            for k, what in (("translator", "Translated by"), ("editor", "Edited by"))
            if d.get(k)
        ]
        imprint = ", ".join(str(d[k]) for k in ("publisher", "place", "year") if d.get(k))
        if imprint:
            rows.append(f'<p class="imprint">{esc(imprint)}</p>')
        return '<section class="titlepage" epub:type="titlepage">\n' + "\n".join(rows) + "\n</section>"

    def colophon(self) -> str:
        d, src = self.d, self.book.config["source"]
        edition = ", ".join(str(d[k]) for k in ("publisher", "place", "year") if d.get(k))
        rows = [
            f"This ebook was made from a scan of the printed book{f' ({esc(edition)})' if edition else ''} by Rebind {__version__}."
        ]
        if src.get("url") or src["type"] in ("iiif", "pdf-link"):
            url = src.get("url") or src["ref"]
            rows.append(f'The scan is at <a href="{esc(url)}">{esc(url)}</a>.')
        policy = [
            "Words broken at the ends of lines have been joined.",
            "Running heads, page numbers and printers’ marks have been left out; the printed "
            "page numbers are kept as invisible markers.",
            "Quotation marks and dashes follow modern setting.",
        ]
        if self.book.settings["long_s"] != "keep" and (self.book.read_json("pages", "print.json") or {}).get("print") == "old":
            policy.append("The long s (ſ) is printed as s.")
        if any(s["notes"] for s in self.sections):
            policy.append("Footnotes are numbered afresh in each chapter.")
        rows.append(" ".join(policy) + " Spelling and misprints are as in the original.")
        rows.append(
            "The text was read twice by different programs and compared."
            + (f" {self.lost} places are still marked as doubtful in the report that came with this book." if self.lost else "")
        )
        return (
            '<section epub:type="colophon" role="doc-colophon" aria-label="About this ebook">\n<h2>About This Ebook</h2>\n'
            + "\n".join(f"<p>{r}</p>" for r in rows)
            + "\n</section>"
        )

    # the book

    def write(self, dest: Path, separate_cover: bool = True) -> Path:
        d = self.d
        self.title = (title_case(d["title"]) if (d["title"] or "").isupper() else d["title"]) or "Untitled"
        self.add("css", "book.css", "text/css", CSS)
        self.add("cover-image", "cover.jpg", "image/jpeg", self.cover, "cover-image")
        if separate_cover:
            self.add(
                "cover",
                "cover.xhtml",
                "application/xhtml+xml",
                self.page(
                    "Cover",
                    f'<section epub:type="cover" class="cover"><img src="cover.jpg" role="doc-cover" alt="Cover of {esc(self.title)}"/></section>',
                ),
                spine=True,
            )
        self.add(
            "titlepage",
            "titlepage.xhtml",
            "application/xhtml+xml",
            self.page(self.title, self.title_page(), "frontmatter"),
            spine=True,
        )
        for s in self.sections:
            self.section(s)
        self.add(
            "colophon",
            "colophon.xhtml",
            "application/xhtml+xml",
            self.page("About This Ebook", self.colophon(), "backmatter", "en"),
            spine=True,
        )
        self.toc.append((1, "About This Ebook", "colophon.xhtml"))
        if not self.toc[:-1] and self.sections:
            self.toc.insert(0, (1, self.title, f"{self.sections[0]['id']}.xhtml"))
        start = next(
            (s["id"] for s in self.sections if s["matter"] == "bodymatter"),
            self.sections[0]["id"] if self.sections else "titlepage",
        )
        self.add("nav", "nav.xhtml", "application/xhtml+xml", self.nav(start, separate_cover), "nav")
        self.spine.insert(self.spine.index("titlepage") + 1, "nav")
        self.add("ncx", "toc.ncx", "application/x-dtbncx+xml", self.ncx())
        self.files["EPUB/package.opf"] = self.opf(start, separate_cover).encode()
        self.files["META-INF/container.xml"] = (
            b'<?xml version="1.0" encoding="utf-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            b'<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>\n'
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:

            def put(name: str, data: bytes, how: int) -> None:
                info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.compress_type, info.external_attr = how, 0o644 << 16
                z.writestr(info, data)

            put("mimetype", b"application/epub+zip", zipfile.ZIP_STORED)
            for name in sorted(self.files):
                put(name, self.files[name], zipfile.ZIP_STORED if name.endswith(".jpg") else zipfile.ZIP_DEFLATED)
        write_atomic(dest, buf.getvalue())
        return dest

    def tree(self) -> list[dict]:
        """The contents as a tree, never skipping a level."""
        root: list[dict] = []
        path: list[tuple[int, list[dict]]] = [(0, root)]
        for level, text, href in self.toc:
            while path[-1][0] >= level:
                path.pop()
            node: dict = {"text": text, "href": href, "sub": []}
            path[-1][1].append(node)
            path.append((level, node["sub"]))
        return root

    def nav(self, start: str, separate_cover: bool) -> str:
        long = len(self.toc) > 60  # the page shows the chapters; the reader's own menu still has every heading

        def ol(nodes: list[dict], top: bool = True) -> str:
            return (
                ("<ol>" if top or not long else '<ol hidden="hidden">')
                + "".join(
                    f'<li><a href="{x["href"]}">{esc(x["text"])}</a>{ol(x["sub"], False) if x["sub"] else ""}</li>' for x in nodes
                )
                + "</ol>"
            )

        marks = ([("cover", "cover.xhtml", "Cover")] if separate_cover else []) + [
            ("titlepage", "titlepage.xhtml", "Title Page"),
            ("toc", "nav.xhtml#toc", "Table of Contents"),
            ("bodymatter", f"{start}.xhtml", "Start of the Book"),
        ]
        out = f'<nav id="toc" epub:type="toc" role="doc-toc"><h2>Contents</h2>{ol(self.tree())}</nav>\n'
        out += (
            '<nav epub:type="landmarks" hidden="hidden" title="Landmarks"><ol>'
            + "".join(f'<li><a href="{h}" epub:type="{t}">{x}</a></li>' for t, h, x in marks)
            + "</ol></nav>\n"
        )
        if self.pages:
            out += (
                '<nav epub:type="page-list" role="doc-pagelist" hidden="hidden" title="Pages of the printed book"><ol>'
                + "".join(f'<li><a href="{h}">{esc(x)}</a></li>' for x, h in self.pages)
                + "</ol></nav>"
            )
        return self.page("Contents", out, lang="en")

    def ncx(self) -> str:
        order = 0

        def points(nodes: list[dict]) -> str:
            nonlocal order
            out = ""
            for x in nodes:
                order += 1
                out += f'<navPoint id="n{order}" playOrder="{order}"><navLabel><text>{esc(x["text"])}</text></navLabel><content src="{x["href"]}"/>{points(x["sub"])}</navPoint>'
            return out

        tree = self.tree()
        deep = max((lv for lv, _, _ in self.toc), default=1)
        return (
            f'<?xml version="1.0" encoding="utf-8"?>\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="{self.lang}">'
            f'<head><meta name="dtb:uid" content="{self.urn}"/><meta name="dtb:depth" content="{deep}"/><meta name="dtb:totalPageCount" content="0"/>'
            f'<meta name="dtb:maxPageNumber" content="0"/></head><docTitle><text>{esc(self.title)}</text></docTitle><navMap>{points(tree)}</navMap></ncx>\n'
        )

    @property
    def urn(self) -> str:
        src = self.book.config["source"]
        return f"urn:uuid:{uuid.uuid5(NS, src['ref'] if src['type'] in ('archive', 'iiif', 'pdf-link') else self.book.id)}"

    def opf(self, start: str, separate_cover: bool) -> str:
        d, src = self.d, self.book.config["source"]
        when = (self.book.read_json("stages", "collect.json") or {}).get("at", 0)
        modified = dt.datetime.fromtimestamp(when, dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        m = [
            f'<dc:identifier id="uid">{self.urn}</dc:identifier>',
            f'<dc:title id="t1">{esc(self.title)}</dc:title>',
            '<meta refines="#t1" property="title-type">main</meta>',
            f'<meta refines="#t1" property="file-as">{esc(re.sub(r"^(The|An?) (.+)$", r"\2, \1", self.title))}</meta>',
        ]
        if d.get("subtitle"):
            m += [
                f'<dc:title id="t2">{esc(d["subtitle"])}</dc:title>',
                '<meta refines="#t2" property="title-type">subtitle</meta>',
            ]
        for k, role, tag in (
            ("author", "aut", "creator"),
            ("translator", "trl", "contributor"),
            ("editor", "edt", "contributor"),
        ):
            if d.get(k):
                m += [
                    f'<dc:{tag} id="{k}">{esc(d[k])}</dc:{tag}>',
                    f'<meta refines="#{k}" property="role" scheme="marc:relators">{role}</meta>',
                    f'<meta refines="#{k}" property="file-as">{esc(file_as(d[k]))}</meta>',
                ]
        m += [
            '<dc:contributor id="tool">Rebind</dc:contributor>',
            '<meta refines="#tool" property="role" scheme="marc:relators">bkp</meta>',
            f"<dc:language>{self.lang}</dc:language>",
        ]
        if d.get("year"):
            m.append(f"<dc:date>{esc(str(d['year']))}</dc:date>")
        if d.get("publisher"):
            m.append(f"<dc:publisher>{esc(d['publisher'])}</dc:publisher>")
        if src.get("url") or src["type"] in ("iiif", "pdf-link"):
            m.append(f"<dc:source>{esc(src.get('url') or src['ref'])}</dc:source>")
        if src.get("rights"):
            m.append(f"<dc:rights>{esc(src['rights'])}</dc:rights>")
        m += [
            f'<meta property="dcterms:modified">{modified}</meta>',
            '<meta property="schema:accessMode">textual</meta>',
            '<meta property="schema:accessModeSufficient">textual</meta>' if self.figures == self.described else "",
        ]
        features = ["displayTransformability", "readingOrder", "structuralNavigation", "tableOfContents", "unlocked"]
        if self.figures:
            m.append('<meta property="schema:accessMode">visual</meta>')
        if self.figures == self.described:
            features.append("alternativeText")
        if self.pages:
            features += ["pageBreakMarkers", "pageNavigation"]
            edition = ", ".join(str(d[k]) for k in ("title", "publisher", "place", "year") if d.get(k))
            m.append(f'<meta property="pageBreakSource">{esc(edition)}</meta>')
        m += [f'<meta property="schema:accessibilityFeature">{f}</meta>' for f in features]
        m += [
            '<meta property="schema:accessibilityHazard">none</meta>',
            '<meta property="schema:accessibilitySummary">A text book made from a scan by software, with headings, a table of contents and the printed page numbers. '
            "It may still hold reading errors.</meta>",
            '<meta name="cover" content="cover-image"/>',
        ]
        items = "\n".join(
            f'<item id="{i}" href="{h}" media-type="{t}"{f" properties={chr(34)}{p}{chr(34)}" if p else ""}/>'
            for i, h, t, p in self.manifest
        )
        spine = "\n".join(f'<itemref idref="{i}"/>' for i in self.spine)
        guide = (
            ('<reference type="cover" title="Cover" href="cover.xhtml"/>' if separate_cover else "")
            + f'<reference type="toc" title="Contents" href="nav.xhtml"/><reference type="text" title="Start" href="{start}.xhtml"/>'
        )
        nl = "\n"
        return (
            f'<?xml version="1.0" encoding="utf-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="{self.lang}" '
            f'prefix="schema: http://schema.org/">\n<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n{nl.join(x for x in m if x)}\n</metadata>\n'
            f'<manifest>\n{items}\n</manifest>\n<spine toc="ncx">\n{spine}\n</spine>\n<guide>{guide}</guide>\n</package>\n'
        )
