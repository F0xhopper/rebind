"""Taking books in: links that must not be followed, files that must not be opened, and the ones that should."""

from __future__ import annotations

import io
import json
import zipfile

import httpx
import pytest
from PIL import Image

from rebind import library
from rebind.book import Book
from rebind.context import Context
from rebind.errors import FileProtected, FileUnreadable, SourceNotSupported, TooLarge
from rebind.ingest import archive, collect, iiif, images, kind_of, net


@pytest.mark.parametrize(
    "address,ok",
    [
        ("8.8.8.8", True),
        ("127.0.0.1", False),
        ("10.0.0.1", False),
        ("169.254.169.254", False),
        ("192.168.1.1", False),
        ("::1", False),
        ("fe80::1", False),
        ("::ffff:127.0.0.1", False),
        ("64:ff9b::7f00:1", False),
        ("100.64.0.1", False),
        ("0.0.0.0", False),
        ("224.0.0.1", False),
        ("2606:4700::1111", True),
    ],
)
def test_private_addresses(address, ok):
    assert net.is_public(address) is ok


def site(monkeypatch, pages, names=None):
    """A pretend internet. Names resolve to a public address unless told otherwise."""
    names = names or {}
    monkeypatch.setattr(net, "resolve", lambda host, port: [names.get(host, "93.184.216.34")])
    seen = []

    def answer(request: httpx.Request) -> httpx.Response:
        url = f"{request.url.scheme}://{request.headers['host']}{request.url.raw_path.decode()}"
        seen.append((url, request.url.host, dict(request.headers)))
        r = pages[url]
        return r(request) if callable(r) else httpx.Response(200, content=r)

    f = net.Fetcher(pause=0, transport=httpx.MockTransport(answer))
    f.seen = seen
    return f


def test_redirects_are_checked_each_time(monkeypatch):
    f = site(
        monkeypatch,
        {"https://good.example/a": lambda r: httpx.Response(302, headers={"location": "http://inside.example/x"})},
        {"inside.example": "10.1.2.3"},
    )
    with pytest.raises(SourceNotSupported, match="private"):
        f.get("https://good.example/a")
    assert len(f.seen) == 1


def test_the_connection_goes_to_the_address_that_was_checked(monkeypatch):
    f = site(monkeypatch, {"https://good.example/a": b"hello"})
    assert f.get("https://good.example/a") == b"hello"
    assert f.seen[0][1] == "93.184.216.34" and "@" not in f.seen[0][2]["user-agent"]


def test_size_limit_and_resumed_download(monkeypatch, tmp_path):
    data = bytes(range(256)) * 400
    state = {"cut": True}

    def serve(r: httpx.Request) -> httpx.Response:
        start = int(r.headers.get("range", "bytes=0-")[6:-1])
        if state.pop("cut", False):
            return httpx.Response(200, content=data[:5000], headers={"content-length": "5000"})
        return httpx.Response(206 if start else 200, content=data[start:])

    f = site(monkeypatch, {"https://good.example/b": serve, "https://good.example/big": b"x" * 5000})
    with pytest.raises(TooLarge):
        f.get("https://good.example/big", max_bytes=1000)
    (tmp_path / "b.part").write_bytes(data[:5000])
    state.clear()
    assert f.download("https://good.example/b", tmp_path / "b").read_bytes() == data
    assert f.seen[-1][2]["range"] == "bytes=5000-"


@pytest.mark.parametrize(
    "ref,want",
    [
        ("https://archive.org/details/francisofassisi00chesuoft", ("archive", "francisofassisi00chesuoft")),
        ("https://archive.org/details/abc123/page/n5/mode/2up", ("archive", "abc123")),
        (
            "https://www.digitale-sammlungen.de/en/view/bsb10863341?page=5",
            ("iiif", "https://api.digitale-sammlungen.de/iiif/presentation/v2/bsb10863341/manifest"),
        ),
        ("https://library.example/iiif/x/manifest.json", ("iiif", "https://library.example/iiif/x/manifest.json")),
        ("https://example.com/book.pdf", ("pdf-link", "https://example.com/book.pdf")),
    ],
)
def test_kinds_of_link(ref, want):
    assert kind_of(ref) == want


@pytest.mark.parametrize(
    "ref",
    [
        "https://books.google.co.uk/books?id=1",
        "https://babel.hathitrust.org/cgi/pt?id=1",
        "https://gallica.bnf.fr/ark:/1",
        "ftp://x/y",
    ],
)
def test_sites_rebind_does_not_fetch_from(ref):
    with pytest.raises(SourceNotSupported):
        kind_of(ref)


def jpeg(colour=200, size=(300, 400)) -> bytes:
    b = io.BytesIO()
    Image.new("L", size, colour).save(b, "JPEG")
    return b.getvalue()


def test_a_manifest_of_each_version(monkeypatch, work):
    v2 = {
        "@type": "sc:Manifest",
        "label": "Old Book",
        "license": "https://creativecommons.org/publicdomain/mark/1.0/",
        "sequences": [
            {
                "canvases": [
                    {
                        "label": "1r",
                        "images": [
                            {"resource": {"@id": "https://l.example/small.jpg", "service": {"@id": "https://l.example/i/1"}}}
                        ],
                    }
                ]
            }
        ],
    }
    v3 = {
        "type": "Manifest",
        "label": {"en": ["New Book"]},
        "rights": "x",
        "items": [
            {
                "label": {"none": ["p. 1"]},
                "items": [{"items": [{"motivation": "painting", "body": {"id": "https://l.example/big.jpg", "type": "Image"}}]}],
            }
        ],
    }
    a, b = iiif.parse(v2), iiif.parse(v3)
    assert (
        a["pages"][0]["service"] == "https://l.example/i/1"
        and b["title"] == "New Book"
        and b["pages"][0]["image"] == "https://l.example/big.jpg"
    )
    f = site(
        monkeypatch,
        {
            "https://l.example/manifest.json": json.dumps(v2).encode(),
            "https://l.example/i/1/full/max/0/default.jpg": lambda r: httpx.Response(501),
            "https://l.example/i/1/full/full/0/default.jpg": jpeg(),
        },
    )
    f._tries = lambda url, h, tries: f._open(url, h)
    book = library.create("https://l.example/manifest.json", work)
    collect(book, Context(book, 0), f)
    assert len(Book(book.root).pages) == 1 and book.details["title"] == "Old Book"
    with pytest.raises(SourceNotSupported):
        iiif.parse({"type": "Collection", "items": []})


def test_an_archive_item(monkeypatch, work):
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f:
        for i in range(3):
            f.writestr(f"x_jp2/x_{i:04d}.jpg", jpeg())
    meta = {
        "metadata": {
            "title": "A Book /",
            "creator": "Chesterton, G. K. (Gilbert Keith), 1874-1936",
            "publisher": "London : Hodder",
            "date": "1923",
            "language": "eng",
            "mediatype": "texts",
            "ocr": "ABBYY FineReader 8.0",
        },
        "files": [{"name": n, "size": "1"} for n in ("x01_jp2.zip", "x01_scandata.xml", "x01_djvu.xml")],
    }
    scan = b"<book><pageData><page><pageType>Color Card</pageType></page><page><pageNumber>1</pageNumber></page><page/></pageData></book>"
    djvu = b'<D><OBJECT width="600" height="800"/><OBJECT width="600" height="800"><LINE><WORD coords="20,60,100,40">Hi</WORD></LINE></OBJECT></D>'
    base = "https://archive.org/download/x01/"
    f = site(
        monkeypatch,
        {
            "https://archive.org/metadata/x01": json.dumps(meta).encode(),
            base + "x01_jp2.zip": z.getvalue(),
            base + "x01_scandata.xml": scan,
            base + "x01_djvu.xml": djvu,
        },
    )
    book = library.create("x01", work)
    collect(book, Context(book, 0), f)
    d = book.details
    assert (d["title"], d["author"], d["place"], d["publisher"], d["year"], d["language"]) == (
        "A Book",
        "G. K. Chesterton",
        "London",
        "Hodder",
        "1923",
        "en",
    )
    assert len(book.pages) == 2 and book.reading("archive", 2)["lines"][0]["words"][0]["box"] == [10, 20, 50, 30]
    meta["metadata"]["access-restricted-item"] = "true"
    with pytest.raises(FileProtected):
        archive.item(site(monkeypatch, {"https://archive.org/metadata/x01": json.dumps(meta).encode()}), "x01")


def test_hostile_archives(tmp_path):
    p = tmp_path / "a.zip"
    with zipfile.ZipFile(p, "w") as z:
        for n in ("../../evil.jpg", "page10.jpg", "page2.jpg", "__MACOSX/page1.jpg", ".hidden.jpg", "notes.txt"):
            z.writestr(n, jpeg())
    assert [n for n, _ in images.zip_images(p)] == ["page2.jpg", "page10.jpg"]
    (tmp_path / "b.zip").write_bytes(b"PK nonsense")
    with pytest.raises(FileUnreadable):
        list(images.zip_images(tmp_path / "b.zip"))
    big = io.BytesIO()
    Image.new("1", (20000, 20000)).save(big, "PNG")
    big.seek(0)
    with pytest.raises(TooLarge):
        images.save_page(big, tmp_path / "x.jpg")


def pdf(tmp_path, body: str, scanned: bool):
    """A PDF made by Typst: one page of real text, or of a picture of text."""
    import typst

    src = tmp_path / "s.typ"
    src.write_text("#set page(width: 300pt, height: 420pt)\n" + body)
    out = tmp_path / "b.pdf"
    if scanned:
        (tmp_path / "s.png").write_bytes(typst.compile(src, format="png", ppi=200))
        src.write_text('#set page(width: 300pt, height: 420pt, margin: 0pt)\n#image("s.png", width: 100%)')
    out.write_bytes(typst.compile(src, format="pdf"))
    return out


def test_pdfs(tmp_path, work):
    words = " ".join(f"word{chr(97 + i)}" for i in range(26))
    book = library.create(str(pdf(tmp_path, words, False)), work)
    collect(book, Context(book, 0))
    assert book.pages[0]["digital"]
    got = [w["text"] for ln in book.reading("digital", 1)["lines"] for w in ln["words"]]
    assert got == words.split()
    book = library.create(str(pdf(tmp_path, words, True)), work)
    collect(book, Context(book, 0))
    assert "digital" not in book.pages[0] and abs(book.pages[0]["width"] - 833) < 5  # at the scan's own resolution
    (tmp_path / "no.pdf").write_bytes(b"<html>not a pdf")
    book = library.create(str(tmp_path / "no.pdf"), work)
    with pytest.raises(FileUnreadable):
        collect(book, Context(book, 0))
