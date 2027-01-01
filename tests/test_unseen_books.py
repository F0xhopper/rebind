"""Faults first met in three books that Rebind had never seen: hymns in two languages, long notes, and chapters with a summary."""

from __future__ import annotations

from typing import Any

from rebind.structure.measure import Line
from test_notes_and_titles import assembler, row

LATIN = ["Luna prima lucet,", "Nocte sub serena,", "Stella parva ducet", "Navem per arenam."]


def lines_of(*texts: tuple[str, str], **more: Any) -> list[Line]:
    return [row(i + 1, text, 0.3 + i / 50, 0.85, ref=ref, **more) for i, (ref, text) in enumerate(texts)]


def test_the_number_of_a_stanza_is_not_a_footnote():
    from rebind.structure.assemble import stanza_numbers
    from rebind.structure.label import footnotes

    page = lines_of(*[("2" if k == 4 else "", t) for k, t in enumerate(LATIN + LATIN)], short=10.0)
    footnotes({1: page})
    assert {ln.label for ln in page} == {"body"}
    for ln in page:
        ln.label = "verse"
    stanza_numbers(page)
    assert page[4].tokens[0] == {"t": "2", "i": False, "stanza": True}
    page = lines_of(*[("2" if k in (2, 4) else "", t) for k, t in enumerate(LATIN + LATIN)], short=10.0)
    page[2].tokens = [*page[2].tokens[1:], page[2].tokens[0]]  # the mark is in the text above: a note in verse
    footnotes({1: page})
    assert page[4].label == "footnote"


def test_a_numbered_paragraph_is_not_a_note_where_notes_have_raised_marks():
    from rebind.structure.label import footnotes

    page = lines_of(
        *[("", "and the words of the text go on")] * 4,
        ("", "25. Nor is it so with the birds,"),
        ("", "as was said above, or the fish."),
    )
    page += [row(8, "See the first book of this work.", 0.9, 0.7, ref="1")]
    page[5].tokens.append({"ref": "1"})
    footnotes({1: page})
    assert [ln.label for ln in page] == ["body"] * 6 + ["footnote"]


def test_points_within_a_note_are_not_notes():
    a = assembler()
    first = row(1, "These are the kinds:", 0.8, 0.7, ref="3", label="footnote")
    point = row(2, "(1) Those that swim.", 0.82, 0.7, label="footnote", indent=0.8)
    a.pages = {1: [first, point]}
    notes = {"mark": "3", "page": 1, "raised": True, "tokens": [{"t": "kinds:"}]}
    assert not a.next_note(point, notes, [first, point])
    assert a.breaks(point, first, notes, 1)


def test_a_note_goes_with_the_chapter_that_has_its_mark():
    a = assembler()
    para = lambda ref: {"type": "p", "tokens": [{"t": "word", "p": 5}, {"ref": ref, "p": 5}]}  # noqa: E731
    notes = [{"mark": m, "page": 5, "box": None, "tokens": []} for m in "12"]
    a.sections = [{"blocks": [para("1")], "raw_notes": []}, {"blocks": [para("2")], "raw_notes": notes}]
    a.notes_by_marks()
    assert [[x["mark"] for x in s["raw_notes"]] for s in a.sections] == [["1"], ["2"]]


def test_a_second_note_on_the_same_line():
    from rebind.structure.assemble import notes_within

    text = row(1, "One thing and another.", 0.3)
    text.tokens += [{"ref": "1"}, {"ref": "2"}]
    note = row(2, "See above.", 0.9, 0.7, ref="1", label="footnote")
    note.tokens += [{"ref": "2"}, {"t": "See"}, {"t": "below."}]
    lines = [text, note]
    notes_within(lines)
    assert [ln.tokens[0].get("ref") for ln in lines[1:]] == ["1", "2"]


def test_the_summary_under_a_title_stands_by_itself():
    from rebind.structure.assemble import summaries

    def page(*title: str) -> list[Line]:
        out = [row(1, title[0], 0.1, label="chapter_heading")]
        out += [row(2 + i, t, 0.12, label="heading_continued") for i, t in enumerate(title[1:])]
        under = row(8, "How the day should begin", 0.2)
        for t in under.tokens:
            t["i"] = True
        return [*out, under, row(9, "As soon as it is light,", 0.3)]

    lines = page("CHAP. IV", "THE MORNING")
    summaries(lines)
    assert [ln.label for ln in lines] == ["chapter_heading", "heading_continued", "summary", "body"]
    lines = page("CHAPTER V")  # the italics are the title itself
    summaries(lines)
    assert "summary" not in {ln.label for ln in lines}


def test_what_stands_above_a_heading_is_read_before_it():
    from rebind.structure.label import above_heads

    left, head, under = row(1, "Luna prima", 0.1), row(5, "36 Another", 0.5, label="sub_heading"), row(6, "Nox ruit", 0.6)
    right = [row(1, "The early moon", 0.1), row(2, "gives her light", 0.2)]
    assert above_heads([left, head, under, *right]) == [left, *right, head, under]
    assert above_heads([left, head, under, right[0]]) == [left, head, under, right[0]]  # one line alone has lost its place


def test_headings_in_capitals():
    from rebind.structure.typography import title_case

    assert title_case("II.—HIS LEADING IDEAS") == "II.—His Leading Ideas"
    assert title_case("34B Veni") == "34B Veni"
    assert title_case("39 A solis ortus") == "39 A solis ortus"


def test_a_bracket_is_upright_if_either_end_is():
    from rebind.structure.typography import typeset

    got = typeset([{"t": "(Life,", "i": True}, {"t": "p.", "i": False}, {"t": "9).", "i": False}])
    assert [(t["t"], t["i"], t["sp"]) for t in got[:2]] == [("(", False, False), ("Life,", True, False)]
    assert [t["t"] for t in typeset([{"t": "(Life)", "i": True}])] == ["(Life)"]


def test_two_volumes_is_not_a_second_note_two():
    a = assembler()
    text = row(1, "One thing and another.", 0.3)
    text.tokens += [{"ref": "2"}]
    lines = [text, row(2, "See his book,", 0.9, 0.7, ref="2", label="footnote"), row(3, "2 vols.", 0.92, 0.7, label="footnote")]
    assert not a.next_note(lines[2], {"mark": "2", "page": 1, "raised": True}, lines)


def test_a_word_of_verse_turned_over_stays_with_its_line():
    from rebind.structure.label import settled
    from rebind.structure.passages import TURN

    lines = [row(1, "A softer sound than this low", 0.3, label="verse", indent=2.0), row(2, "Name,", 0.32, indent=4.5, gap=0.9)]
    settled(lines)
    assert (lines[1].label, lines[1].why) == ("verse", TURN)


def test_a_numbered_stanza_begins_afresh_at_the_top_of_a_page():
    a = assembler()
    a.sections = [{"blocks": []}]
    before = row(1, "And so the night is gone.", 0.9, label="verse", indent=12.0)
    para = {"type": "verse", "tokens": [], "lines": [{}]}
    plain = row(2, "Luna prima lucet,", 0.1, label="verse", indent=12.0)
    assert not a.starts(plain, before, para, "verse", True)
    numbered = row(2, "3 Luna prima lucet,", 0.1, label="verse", indent=12.0)
    numbered.tokens[0]["stanza"] = True
    assert a.starts(numbered, before, para, "verse", True)


def test_a_translation_breaks_where_the_verse_beside_it_does():
    from rebind.structure.assemble import stanza_numbers, stanzas

    left = [row(k, t, k / 20, ref="2" if k == 5 else "", label="verse", gap=0.9) for k, t in enumerate(LATIN + LATIN, 1)]
    # here the space says that every second line begins a stanza
    right = [row(k, "The moon is up", k / 20, label="verse", indent=12.0, gap=1.7 if k % 2 else 0.8) for k in range(1, 9)]
    for ln in right:
        ln.id += "r"
    stanza_numbers(left)
    got = stanzas([*left, *right])
    assert [k for k, begins in got.items() if begins] == [(1, "5"), (1, "5r")]
    assert stanzas([*left, *right[:-1]]) == {}


def test_a_numbered_remark_as_large_as_the_text_is_not_a_note():
    from rebind.structure.label import footnotes

    page = [row(i, "the words of the text go on", i / 12, 0.92) for i in range(1, 8)]
    page += [row(8, "1. Here the poet speaks of night,", 0.8, 0.92), row(9, "and here he speaks of day.", 0.85, 0.92)]
    footnotes({1: page})
    assert {ln.label for ln in page} == {"body"}


def test_signs_and_figures_in_references():
    from rebind.structure.assemble import section_signs

    ln = row(1, "ch. iv. 7", 0.5)
    ln.tokens.insert(2, {"ref": "§"})
    section_signs([ln])
    assert [t["t"] for t in ln.tokens] == ["ch.", "iv.", "§", "7"]
    tokens = [{"t": "(540-"}]
    assembler().run_on(tokens, [{"t": "604)"}, {"t": "Pope"}], 1)
    assert [t["t"] for t in tokens] == ["(540-604)", "Pope"]


def test_a_quotation_closed_before_a_dash_opens_rightly():
    from rebind.structure.typography import typeset

    assert typeset([{"t": "'evil"}, {"t": "is"}, {"t": "not,'—that"}])[0]["t"] == "‘evil"


def test_a_run_of_numbered_headings():
    from rebind.structure.label import numbered_heads

    def page(n: int, number: str, gap: float = 1.6) -> list[Line]:
        rows = [("and so the text goes on to its end.", 1.0), (f"QUESTION {number}.—Whether the sea is deeper", gap)]
        rows += [("than the sky is high.", 0.9), ("The sea is measured with a line.", 1.4)]
        out = [row(k, t, k / 9, gap=g) for k, (t, g) in enumerate(rows, 1)]
        for ln in out:
            ln.page = n
        return out

    pages = {k: page(k, number) for k, number in enumerate(("IV", "V", "VI", "VII"), 1)}
    numbered_heads(pages)
    assert all([ln.label for ln in p] == ["body", "section_heading", "heading_continued", "body"] for p in pages.values())
    for pages in (
        {k: page(k, number) for k, number in enumerate(("IV", "V", "VI"), 1)},  # too few to tell
        {k: page(k, number) for k, number in enumerate(("IV", "II", "IX", "I"), 1)},  # not in order: references
        {k: page(k, number, 1.0) for k, number in enumerate(("IV", "V", "VI", "VII"), 1)},  # in the run of the text
    ):
        numbered_heads(pages)
        assert {ln.label for p in pages.values() for ln in p} == {"body"}


def test_italics_that_begin_after_a_dash():
    from rebind.structure.typography import typeset
    from rebind.text import parse_line

    got = typeset(parse_line("Question II.—_Whether it is_ so"))
    assert [(t["t"], t["i"], t["sp"]) for t in got[1:4]] == [("II.—", False, True), ("Whether", True, False), ("it", True, True)]


def test_a_double_bar_is_a_note_mark():
    from rebind.text import parse_line

    got = parse_line("over Justin § and Irenæus ||), in his")
    assert [t.get("ref") or t["t"] for t in got] == ["over", "Justin", "§", "and", "Irenæus),", "‖", "in", "his"]
    assert parse_line("|| Apology, towards the end.")[0] == {"ref": "‖"}


def test_no_space_after_the_dash_in_a_title():
    from rebind.text import parse_line
    from test_notes_and_titles import assembler

    b = {"level": 2, "page": 1, "lines": [parse_line("QUESTION II.—_Whether the sea_"), parse_line("_is deep._")]}
    assembler().title_of({"title": ""}, b)
    assert b["name"] == "Question II.—Whether the sea is deep"


def test_the_numbers_of_notes_are_not_added_to_the_text_again():
    from rebind.reconcile.settle import only_marks

    lines = [
        {"tokens": [{"t": "to"}, {"t": "Nature."}, {"ref": "2"}]},
        {"tokens": [{"ref": "1"}, {"t": "i."}, {"t": "e."}]},
    ]
    d = {"at": [[0, 1], [1, 1], [1, 2]], "after": None}
    assert only_marks(d, lines, ["Nature.2", "1", "i.e."])
    assert not only_marks(d, lines, ["Nature.3", "1", "i.e."])
    lines = [{"tokens": [{"t": "own"}, {"t": "accord,"}]}, {"tokens": [{"ref": "17"}, {"t": "Life."}]}]
    assert only_marks({"at": [], "after": [0, 1]}, lines, ["17"])
    assert not only_marks({"at": [], "after": [0, 0]}, lines, ["17"])


def test_a_running_head_is_not_part_of_the_answer():
    from rebind.reconcile.settle import without_head

    d = {"first": ["favour"], "second": ["THE", "SENSES", "159", "avour"], "answer": "neither", "text": "THE SENSES 159 favour"}
    without_head(d, ["thesenses159"])
    assert (d["answer"], d["text"]) == ("neither", "favour")
    d = {"first": ["favour"], "second": ["my", "favour"], "answer": "second", "text": ""}
    without_head(d, ["thesenses159"])
    assert d["answer"] == "second"


def test_ligatures_are_the_same_on_every_page():
    from rebind.structure.assemble import ligatures

    pages = {1: [row(1, "quæ gloriæ sæcula " * 12, 0.1)], 2: [row(1, "Quae Israel does paternae poet", 0.1)]}
    ligatures(pages)
    assert [t["t"] for t in pages[2][0].tokens] == ["Quæ", "Israel", "does", "paternæ", "poet"]
    pages = {1: [row(1, "quæ", 0.1)], 2: [row(1, "quae naturae quae", 0.1)]}
    ligatures(pages)
    assert [t["t"] for t in pages[2][0].tokens] == ["quae", "naturae", "quae"]


def test_a_title_cited_in_italics_elsewhere():
    from rebind.structure.assemble import cited_titles

    def note(words: str, italic: bool) -> Line:
        ln = row(1, words, 0.9)
        ln.label = "footnote"
        for t in ln.tokens:
            t["i"] = italic and t["t"] == "Life,"
        return ln

    pages = {n: [note("See Life, ch. xi.", n != 4)] for n in (1, 2, 3, 4)}
    cited_titles(pages)
    assert [t["i"] for t in pages[4][0].tokens] == [False, True, False, False]


def test_a_list_of_contents_is_not_a_run_of_headings():
    from rebind.structure.label import numbered_heads

    lines = [row(k, f"CHAP. {k}. Of the sea and the sky", k / 9, gap=1.5) for k in range(1, 9)]
    numbered_heads({1: lines})
    assert {ln.label for ln in lines} == {"body"}
