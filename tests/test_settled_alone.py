"""Rebind settles its own doubts: old spellings are kept, worn type is not taken for spelling, and the author is the author."""

from __future__ import annotations

import collections

import pytest

from rebind import build
from rebind.reconcile.settle import damage, rule, spelling
from rebind.structure.assemble import place_name, stanza_numbers
from rebind.structure.details import settle_names
from rebind.structure.measure import Line
from rebind.text import parse_line


@pytest.mark.parametrize(
    ("modern", "printed"),
    [("undefiled", "undefilèd"), ("surprised", "surprized"), ("ancient", "antient"), ("receive", "recieve"), ("wagon", "waggon")],
)
def test_an_older_spelling_is_asked_about_and_not_tidied(modern, printed):
    assert spelling(modern, printed)
    assert rule({"kind": "word", "first": [modern], "second": [printed]}, collections.Counter(), False) == "ask"


@pytest.mark.parametrize(("word", "worn"), [("from", "trom"), ("built", "bu'lt"), ("history", "his'ory"), ("class", "elass")])
def test_worn_type_is_no_spelling(word, worn):
    assert not spelling(word, worn)
    assert rule({"kind": "word", "first": [word], "second": [worn]}, collections.Counter(), False) == "rule"


def test_good_words_are_not_turned_into_broken_ones():
    def judged(line: list[str], at: int, new: str) -> str:
        lines = [{"tokens": [{"t": w} for w in line]}]
        d = {"answer": "second", "first": [line[at]], "second": [new], "at": [[0, at]]}
        return damage(d, lines, collections.Counter())

    assert judged(["communi-", "cating"], 1, "eating")
    assert judged(["sacrament;", "for,"], 1, "or,")
    assert judged(["the", "British"], 1, "Brit:sh")
    assert not judged(["a", "sing'le"], 1, "single")
    assert not judged(["the", "founded"], 1, "sounded")


def line(text: str, label: str = "verse") -> Line:
    return Line(1, "0", [{"t": w} for w in text.split()], [0, 0, 9, 9], text=text, label=label)


def test_a_stanza_number_too_small_to_read_is_left_out():
    lines = [line("[?] Of fish"), line("a [?] word"), line("[?] Of trees", "body")]
    stanza_numbers(lines)
    assert [ln.tokens[0]["t"] for ln in lines] == ["Of", "a", "[?]"]


def test_the_translator_is_not_the_author():
    class Fake:
        def __init__(self):
            self.details = {"author": "J. Smith", "translator": ""}

        def save(self):
            pass

    page = "The Names, by Dionysius. Translated by J. Smith"
    b = Fake()
    settle_names(b, {"author": "Dionysius", "translator": "J. Smith"}, page)
    assert b.details == {"author": "Dionysius", "translator": "J. Smith"}
    for said in (
        {"author": "J. Smith", "translator": ""},
        {"author": "Somebody Else", "translator": "J. Smith"},
        {"author": "", "translator": "J. Smith"},
    ):
        b = Fake()
        settle_names(b, said, page)
        assert b.details["author"] == "J. Smith"


def test_a_mark_before_a_dash():
    assert [t.get("ref") or t["t"] for t in parse_line("is non-existent)^2—if this")] == [
        "is",
        "non-existent)",
        "2",
        "—if",
        "this",
    ]


def test_a_page_found_to_be_text_is_read_before_the_book_is_built(monkeypatch):
    done = []
    answers = iter([True, False])
    for name in ("collect", "prepare", "read", "settle", "label", "who_wrote"):
        monkeypatch.setattr(build, name, lambda *_, name=name: done.append(name))
    monkeypatch.setattr(build, "proof", lambda *_: done.append("proof") or next(answers))
    monkeypatch.setattr(build, "build", lambda *_: {})

    class Ctx:
        def check_cancelled(self):
            pass

    class Book:
        def event(self, *_, **__):
            pass

    build.run(Book(), Ctx())
    assert done[-5:] == ["proof", "read", "settle", "label", "proof"] and done.count("proof") == 2


def test_a_place_name_split_inside_a_line():
    assert place_name("Ash", "ton") and place_name("San", "born")
    assert not place_name("Virgin", "born") and not place_name("God", "fearing")
