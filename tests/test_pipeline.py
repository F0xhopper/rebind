"""The whole chain on the small book: from page images to a checked EPUB."""

from __future__ import annotations

import re
import zipfile

import pytest

import fake
from rebind import corrections, library
from rebind.build import build, run
from rebind.context import Context
from rebind.errors import CapReached, PageUnread, ProviderCredit
from rebind.eval.score import epub_paragraphs


def make(scans, work, cap=5.0):
    book = library.create(str(scans), work)
    return book, run(book, Context(book, cap))


def text_of(book, r):
    return epub_paragraphs(book.path("out", r["files"]["epub"]))


def expected():
    return [p.replace("abbey", "abbey") for ps in fake.PARAS.values() for p in ps]


def test_every_word_and_paragraph_comes_through(scans, work, engines):
    book, r = make(scans, work)
    paras = [p["text"] for p in text_of(book, r) if p["kind"] == "p"]
    assert paras == expected()
    assert [h["title"] for h in r["outline"]] == ["Chapter I: The Bridge", "Chapter II: The Oak"]
    assert (
        r["details"]["title"] == "The Forest Road" and r["details"]["author"] == "Jane Example" and r["details"]["year"] == "1901"
    )
    assert r["review"] == []


def test_the_epub_passes_epubcheck(scans, work, engines):
    _, r = make(scans, work)
    if not r["validation"]["ran"]:
        pytest.skip("EPUBCheck is not installed")
    assert (r["validation"]["errors"], r["validation"]["warnings"]) == (0, 0), r["validation"]["messages"]


def test_notes_page_marks_and_cover(scans, work, engines):
    book, r = make(scans, work)
    with zipfile.ZipFile(book.path("out", r["files"]["epub"])) as z:
        assert z.infolist()[0].filename == "mimetype" and z.infolist()[0].compress_type == 0
        body = "".join(z.read(n).decode() for n in z.namelist() if re.search(r"/s\d+\.xhtml", n))
        nav, opf = z.read("EPUB/nav.xhtml").decode(), z.read("EPUB/package.opf").decode()
        refs, notes = re.findall(r'href="#([\w-]+)" class="noteref"', body), re.findall(r'<aside id="([\w-]+)"', body)
        assert refs == notes and len(notes) == 1
        assert "gives another date" in body
        for name in z.namelist():
            assert name == "mimetype" or name.startswith(("EPUB/", "META-INF/"))
    marks = re.findall(r'role="doc-pagebreak" aria-label="(\w+)"', body)
    assert marks == [str(i + 1) for i in range(len(marks))] and len(marks) >= 3
    assert nav.count('epub:type="page-list"') == 1 and 'properties="cover-image"' in opf
    assert "THE FOREST ROAD" not in body, "a running head got into the text"


def test_the_same_input_gives_the_same_bytes(scans, work, engines):
    book, r = make(scans, work)
    path = book.path("out", r["files"]["epub"])
    once = path.read_bytes()
    build(book, Context(book, 0))
    assert path.read_bytes() == once


def test_a_second_run_pays_for_nothing(scans, work, engines):
    book, _ = make(scans, work)
    before = len(engines.calls)
    run(book, Context(book, 5))
    assert len(engines.calls) == before


def test_the_checkers_mistake_is_settled_and_the_readers_is_corrected(scans, work, engines):
    engines.misread = {"bridge": "hridge"}
    engines.slips = {"youngest": "strongest"}
    book, r = make(scans, work)
    assert [p["text"] for p in text_of(book, r) if p["kind"] == "p"] == expected()
    assert [c["was"] for c in r["changed"]] == ["strongest"]


def test_a_line_the_reader_drops_is_found(scans, work, engines):
    lost = fake.PAGES[2]["lines"][5]["text"]
    engines.dropped = {lost}
    book, r = make(scans, work)
    assert [p["text"] for p in text_of(book, r) if p["kind"] == "p"] == expected()
    assert any(c.startswith("read 3") for c in engines.calls[1:])


def test_what_the_judge_cannot_settle_goes_to_review_and_a_person_can_settle_it(scans, work, engines):
    engines.slips, engines.judge = {"torrent": "current"}, lambda a, b: ("?", "")
    book, r = make(scans, work)
    item = next(i for i in r["review"] if i["now"].startswith("current"))
    assert "torrent" in item["candidates"][1]
    corrections.add(
        book, corrections.Correction(item["page"], item["box"], "text", item["now"], "torrent,", f"item:{item['id']}")
    )
    paid = len(engines.calls)
    r = build(book, Context(book, 0))
    assert len(engines.calls) == paid
    assert [p["text"] for p in text_of(book, r) if p["kind"] == "p"] == expected() and r["review"] == []


def test_other_corrections(scans, work, engines):
    book, r = make(scans, work)
    add = lambda *a: corrections.add(book, corrections.Correction(*a))  # noqa: E731
    add(None, None, "metadata", "author", "Somebody Else")
    ln = next(x for x in book.read_json("text", "0003.json")["lines"] if x["tokens"][0].get("t") == "Towards")
    add(3, ln["box"], "join", "", "")
    r = build(book, Context(book, 0))
    paras = [p["text"] for p in text_of(book, r) if p["kind"] == "p"]
    assert r["details"]["author"] == "Somebody Else" and len(paras) == len(expected()) - 1


def test_the_cap_stops_the_book_and_raising_it_carries_on(scans, work, engines):
    book = library.create(str(scans), work)
    with pytest.raises(CapReached):
        run(book, Context(book, 0.004))
    assert book.spent() <= 0.004
    r = run(book, Context(book, 5))
    assert [p["text"] for p in text_of(book, r) if p["kind"] == "p"] == expected()


def test_no_credit_pauses_after_one_call(scans, work, engines):
    book = library.create(str(scans), work)
    engines.credit_after = 0
    from rebind import read

    pages = read.in_scope(book)
    assert pages == []
    with pytest.raises(ProviderCredit):
        run(book, Context(book, 5))


def test_a_page_that_cannot_be_read_stops_the_book(scans, work, engines):
    engines.unread = {4}
    book = library.create(str(scans), work)
    with pytest.raises(PageUnread) as e:
        run(book, Context(book, 5))
    assert e.value.extra["pages"] == [4] and not book.path("out").exists()
    book.settings["use_second"] = "4"
    r = run(book, Context(book, 5))
    assert [p["text"] for p in text_of(book, r) if p["kind"] == "p"] == expected()
