"""The last check: what counts as a fault, what is mended, and what is left to a person."""

from __future__ import annotations

from typing import Any

from rebind import library, proof
from rebind.build import run
from rebind.context import Context
from rebind.eval.score import epub_paragraphs
from rebind.structure.measure import Line

TEXT = "[1: heading, level 1] The Oak\n[2: paragraph] He came to the oak and sat. Then he went _home_ again.^{3} (goes on)\n[3: note 3] See the map."


def fault(kind: str, ebook: str, print_: str = "", block: int = 2) -> dict:
    return {"kind": kind, "block": block, "ebook": ebook, "print": print_}


def row(ident: int, text: str, label: str = "body", **more: Any) -> Line:
    tokens = [
        {"t": w, "i": False, "box": [100 + 50 * k, ident * 40, 140 + 50 * k, ident * 40 + 30]} for k, w in enumerate(text.split())
    ]
    return Line(1, str(ident), tokens, [100, ident * 40, 900, ident * 40 + 30], text=text, label=label, **more)


def test_a_fault_must_quote_the_book_and_differ_from_the_print():
    assert proof.real(fault("wrong_word", "and sat.", "and fat?"), TEXT) is False  # only a long s
    assert proof.real(fault("wrong_word", "he went", "she went"), TEXT)
    assert not proof.real(fault("wrong_word", "he wept", "she went"), TEXT)  # not in the book
    assert not proof.real(fault("wrong_word", "again.", "again.3"), TEXT)  # the number of a note
    assert not proof.real(fault("missing_text", "oak and sat.", "Then he went"), TEXT)  # it is there
    assert not proof.real(fault("missing_text", "again.", "apolo-"), TEXT)  # half a word
    assert not proof.real(fault("heading_lost", "The Oak", "The Oak", 1), TEXT)  # it is a heading


def test_a_word_broken_between_pages_is_no_fault():
    texts = {
        1: "[1: paragraph] the indi viduating",
        2: "[1: paragraph] conditions. But so far",
        3: "[1: paragraph] Therefore it is",
    }
    texts[1] = "[1: paragraph] of the individuating"
    assert proof.at_an_edge(fault("missing_text", "", "dividuating", 1), 2, texts)
    assert proof.at_an_edge(fault("missing_text", "so far", "There-", 1), 2, texts)
    assert not proof.at_an_edge(fault("missing_text", "", "under these", 1), 2, texts)


def test_layout_is_mended_only_where_a_printed_line_begins():
    lines = [row(1, "Accident: that which is"), row(2, "in another."), row(3, "Being: that which is.")]
    text = "[1: list entry] Accident: that which is in another. Being: that which is."
    (c,) = proof.layout(fault("split", "Being: that which is.", block=1), 1, text, lines)
    assert (c.action, c.box) == ("split", lines[2].box)
    assert proof.layout(fault("split", "which is in another.", block=1), 1, text, lines) == []
    verse = [row(1, "The mocking echoes here"), row(2, "Will only sigh")]
    got = proof.layout(
        fault("verse", "The mocking echoes", block=1), 1, "[1: paragraph] The mocking echoes here Will only sigh", verse
    )
    assert [c.now for c in got] == ["verse", "verse"]


def built(scans, work) -> tuple[Any, dict, str]:
    book = library.create(str(scans), work)
    r = run(book, Context(book, 5.0))
    return book, r, " ".join(p["text"] for p in epub_paragraphs(book.path("out", r["files"]["epub"])))


def test_the_last_check_mends_with_the_judge_and_leaves_the_rest(scans, work, engines):
    engines.slips, engines.misread = {"staff": "stuff"}, {"staff.": "stuff."}  # both readings wrong: nothing earlier can see it
    engines.faults = {3: [fault("wrong_word", "a stuff.", "a staff.", 0), fault("heading_false", "remembered every", "", 0)]}
    book, r, text = built(scans, work)
    assert "in front with a staff." in text and "stuff" not in text
    assert [(i["kind"], i["fault"]) for i in r["review"]] == [("last_check", "heading_false")]
    assert [m["now"] for m in r["last_check"]["mended"]] == ["staff."]
    paid = len(engines.calls)
    run(book, Context(book, 5.0))  # nothing has changed, so nothing is paid for again
    assert len(engines.calls) == paid


def test_a_fault_the_judge_denies_is_dropped(scans, work, engines):
    engines.faults = {3: [fault("wrong_word", "with a staff.", "with a stiff.", 0)]}
    _, r, text = built(scans, work)
    assert "with a staff." in text and r["review"] == [] and r["last_check"]["mended"] == []


def test_a_mend_the_second_look_objects_to_is_taken_back(scans, work, engines):
    engines.judge = lambda a, b: ("B", "")  # a judge that agrees to anything
    engines.faults = {
        3: [fault("wrong_word", "with a staff.", "with a stiff.", 0), fault("wrong_word", "with a stiff.", "with a staff.", 0)]
    }
    book, r, text = built(scans, work)
    assert "with a staff." in text and r["last_check"]["mended"] == []
    run(book, Context(book, 5.0))
    assert proof.mends(book) == []


def test_a_lost_heading_is_not_mended_with_a_word_from_elsewhere():
    text = "[1: verse] The Name of Names\nA sweeter sound than Thy blest\nName,"
    lines = [row(1, "The Name of Names", "verse", short=4.0), row(2, "A sweeter sound than Thy blest", "verse")]
    lines.append(row(3, "Name,", "verse", short=9.0))
    got = proof.layout(fault("heading_lost", "The Name of Names", block=1), 1, text, lines)
    assert [c.was for c in got] == ["The Name of Names"]
