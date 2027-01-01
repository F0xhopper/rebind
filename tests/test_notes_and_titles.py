"""Footnotes against numbered lists, numbers over titles, and what the title page and the contents add."""

from __future__ import annotations

from typing import Any

from rebind.structure.measure import Line


def row(ident: int, text: str, at: float, size: float = 1.0, ref: str = "", **more: Any) -> Line:
    tokens: list[dict] = [{"ref": ref}] if ref else []
    tokens += [{"t": t} for t in text.split()]
    return Line(1, str(ident), tokens, [100, ident * 40, 900, ident * 40 + 30], text=text, at=at, size=size, **more)


def assembler() -> Any:
    from rebind.structure.assemble import Assembler

    a: Any = Assembler.__new__(Assembler)
    a.stanzas = {}
    a.issues, a.sections, a.details, a.hyphens, a.fixes = [], [], {"title": "On Small Things"}, [], []
    return a


def test_a_numbered_list_in_small_type_is_not_footnotes():
    from rebind.structure.label import footnotes

    works = [row(i, f"{i}. A work of his, 126{i}.", 0.3 + i / 20, 0.9) for i in range(1, 9)]
    footnotes({1: works})
    assert {ln.label for ln in works} == {"body"}
    text = [row(1, "The words of the text go on", 0.2, ref="1"), row(2, "and on to the foot of it.", 0.3)]
    notes = [row(3, "See the first book.", 0.8, 0.85, ref="1"), row(4, "See the second book.", 0.85, 0.85, ref="2")]
    footnotes({1: text + notes})
    assert [ln.label for ln in text + notes] == ["body", "body", "footnote", "footnote"]


def test_a_number_over_a_title_belongs_to_it():
    from rebind.structure.label import settled

    a = row(1, "II", 0.3, indent=10, short=10)
    b = row(2, "The Order of Things", 0.35, indent=5, short=5, gap=2.0, label="section_heading")
    settled([a, b])
    assert (a.label, b.label) == ("section_heading", "heading_continued")
    c = row(3, "2", 0.5, indent=10, short=10, label="section_heading")
    d = row(4, "A Title Nearly as Wide as the Page", 0.55, indent=1, short=1, gap=2.0)
    settled([c, d])
    assert d.label == "heading_continued"


def test_a_line_of_a_note_that_opens_with_a_figure_is_not_a_new_note():
    a = assembler()
    notes = {"mark": "4", "page": 1}
    line = row(9, "335 and the lines after it.", 0.9, 0.85)
    assert not a.next_note(line, notes, [line])
    assert a.next_note(row(9, "5 See above.", 0.9, 0.85), notes, [])


def run(a: Any, *pairs: tuple[str, str]) -> list[int]:
    s: dict = {"notes": [], "raw_notes": [], "blocks": []}
    for page, (ref, foot) in enumerate(pairs, 1):
        s["blocks"].append({"type": "p", "tokens": [{"t": "word", "p": page}, {"ref": ref, "p": page}]})
        s["raw_notes"].append({"mark": foot, "page": page, "box": None, "tokens": [{"t": "note"}]})
    a.match_notes(s)
    marks = [t["note"] for b in s["blocks"] for t in b["tokens"] if "note" in t]
    assert marks == [n["number"] for n in s["notes"]]
    return marks


def test_notes_keep_their_printed_numbers():
    assert run(assembler(), ("12", "12"), ("18", "18"), ("14", "14"), ("15", "15")) == [12, 13, 14, 15]
    assert run(assembler(), ("*", "*"), ("*", "*")) == [1, 2]
    assert run(assembler(), ("1", "1"), ("1", "1"), ("1", "1")) == [1, 2, 3]  # they begin again on each page


def test_a_note_number_read_into_a_word_is_a_mark():
    from rebind.reconcile.settle import note_number

    opening = [{"tokens": [{"ref": "4"}, {"t": '"The'}]}]
    assert note_number({"first": ['"The'], "second": ['4"The'], "at": [[0, 1]]}, opening)
    ends = [{"tokens": [{"t": "10-13."}]}, {"tokens": [{"ref": "33"}, {"t": "Of"}]}]
    assert note_number({"first": ["10-13."], "second": ["I0-13\ufffe", "33"], "at": [[0, 0]]}, ends)
    assert not note_number({"first": ["10-13."], "second": ["10-18."], "at": [[0, 0]]}, ends)


def test_the_translator_is_read_from_the_title_page():
    from rebind.structure.details import translator

    assert translator(["ON SMALL THINGS", "Translated from the Latin with", "a Preface by", "JOHN Q. SMITH"]) == "John Q. Smith"
    assert translator(["Translated by Mary Jones"]) == "Mary Jones"
    assert translator(["ON SMALL THINGS", "BY", "A. WRITER"]) == ""


def test_a_prefix_is_never_half_of_a_compound():
    import collections

    a = assembler()
    a.vocab = collections.Counter()
    assert a.hyphen({"t": "con-"}, {"t": "tend"}, 1)["t"] == "contend"


def test_a_name_in_opening_capitals_keeps_its_capital():
    import collections

    a = assembler()
    a.forms = collections.defaultdict(collections.Counter)
    assert [a.normal_case(w) for w in ("ROCCASECCA", "INDEED", "THOMAS")] == ["Roccasecca", "indeed", "Thomas"]


def test_italics_run_over_the_end_of_a_line():
    from rebind.text import carry_italics, parse_line

    def italic(*lines: str) -> list[list[bool]]:
        return [[t["i"] for t in parse_line(x) if "t" in t] for x in carry_italics(list(lines))]

    assert italic("He also wrote _The", "Life of Johnson,_ by Boswell") == [
        [False, False, False, True],
        [True, True, True, False, False],
    ]
    assert italic("the book _On Being_", "and the book _On Essence_ too")[1] == [False, False, False, True, True, False]
    assert italic("said (_ad", "hoc_) as a rule") == [[False, True], [True, False, False, False]]


def test_one_word_in_single_quotes_opens_rightly():
    from rebind.structure.typography import typeset

    words = [t["t"] for t in typeset([{"t": w} for w in "sense of 'form': and 'this' is".split()], "modern")]
    assert words == ["sense", "of", "‘form’:", "and", "‘this’", "is"]


def test_a_name_broken_at_the_end_of_a_line_is_joined():
    import collections

    a = assembler()
    a.vocab = collections.Counter()
    assert a.hyphen({"t": "Mari-"}, {"t": "tain,"}, 1)["t"] == "Maritain,"
    assert a.hyphen({"t": "Stratford-"}, {"t": "upon"}, 1)["t"] == "Stratford-upon"
    assert a.hyphen({"t": "Ashby-de-"}, {"t": "la-Zouch,"}, 1)["t"] == "Ashby-de-la-Zouch,"
    assert a.hyphen({"t": "Dubba-"}, {"t": "in"}, 1)["t"] == "Dubbain"
