"""Putting back note marks that the reader missed."""

from __future__ import annotations

from rebind import marks
from rebind.structure.measure import Line


def page() -> list[Line]:
    def line(k: int, text: str, label: str = "body", ref: str = "") -> Line:
        tokens: list[dict] = [{"ref": ref}] if ref else []
        tokens += [{"t": w, "box": [i * 50, k * 40, i * 50 + 40, k * 40 + 30]} for i, w in enumerate(text.split())]
        return Line(1, str(k), tokens, [0, k * 40, 900, k * 40 + 30], text=text, label=label)

    return [
        line(1, "The birds sang in the wood, and"),
        line(2, "the fish swam in the wood, too."),
        line(3, "Of Birds, ii.", "footnote", "4"),
        line(4, "Of Fish, iii.", "footnote", "5"),
    ]


def said(*rows: tuple[str, str, str]) -> list[dict]:
    return [dict(zip(("mark", "before", "after"), r, strict=True)) for r in rows]


def test_each_mark_goes_after_its_word():
    lines = page()
    found = marks.places(said(("4", "in the wood,", "and"), ("5", "in the wood,", "too.")), lines, marks.feet(lines))
    lines[0].tokens.append({"ref": "5"})  # the reader had one, in the wrong place
    marks.put(lines, found)
    assert [[t.get("ref") or t["t"] for t in ln.tokens][5:8] for ln in lines[:2]] == [
        ["wood,", "4", "and"],
        ["wood,", "5", "too."],
    ]
    assert lines[2].tokens[0] == {"ref": "4"}


def test_an_answer_that_does_not_account_for_every_note_is_not_used():
    lines = page()
    want = marks.feet(lines)
    assert marks.places(said(("4", "in the wood,", "and")), lines, want) == []
    assert marks.places(said(("4", "in the wood,", ""), ("5", "fish swam in", "the")), lines, want) == []  # two places
    assert marks.places(said(("4", "in the field,", "and"), ("5", "fish swam in", "the")), lines, want) == []
    before = [list(ln.tokens) for ln in lines]
    marks.put(lines, [])
    assert [ln.tokens for ln in lines] == before


def test_a_part_and_a_chapter_over_one_title():
    from test_notes_and_titles import assembler

    b = {"level": 1, "page": 1, "lines": [[{"t": w} for w in x.split()] for x in ("THE FIFTH HOUSE", "CHAPTER I.", "OF BIRDS")]}
    s = {"title": ""}
    assembler().title_of(s, b)
    assert s["title"] == "The Fifth House, Chapter I: Of Birds"


def test_a_raised_eleven_read_as_a_quotation_mark():
    lines = page()
    lines[1].tokens[-1]["t"] = "too.”"
    for ln, ref in zip(lines[2:], ("10", "11"), strict=True):
        ln.tokens[0]["ref"] = ref
    found = marks.places(said(("10", "in the wood,", "and"), ("11", "the wood, too.", "")), lines, marks.feet(lines))
    marks.put(lines, found)
    assert lines[1].tokens[-2]["t"] == "too." and lines[1].tokens[-1] == {"ref": "11"}


def test_italics_between_asterisks():
    from rebind.text import parse_line

    got = parse_line("^6 *Of Birds.* ch. 2. *Fish*, ii. and a note*")
    assert [t["t"] for t in got if t.get("i")] == ["Of", "Birds.", "Fish,"]
    assert got[0] == {"ref": "6"} and got[-1] == {"ref": "*"}


def test_a_raised_one_read_as_an_apostrophe():
    for word, mended in (("few'", "few"), ("fathers'", "fathers'")):
        lines = page()
        lines[0].tokens[-1]["t"] = word
        marks.put(lines, [{"mark": "1", "box": lines[0].tokens[-1]["box"], "quoted": False}])
        assert lines[0].tokens[-2]["t"] == mended
