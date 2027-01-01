"""What is seen on the page, put together with what the rules found."""

from rebind.structure.look import SIDE, merge, whole
from rebind.structure.measure import Line


def line(i: int, text: str, label: str = "body", **k) -> Line:
    ln = Line(page=1, id=str(i), text=text, tokens=[{"t": w} for w in text.split()], box=[0, 50 * i, 900, 50 * i + 40])
    ln.label, ln.why = label, k.pop("why", "a rule")
    for name, v in {"indent": 0.0, "short": 0.0, "gap": 1.0, **k}.items():
        setattr(ln, name, v)
    return ln


def block(first: int, last: int, kind: str, continues: bool = False) -> dict:
    return {"first": first, "last": last, "kind": kind, "continues": continues}


def labels(lines: list[Line]) -> list[str]:
    return [ln.label for ln in lines]


def test_an_answer_that_leaves_a_line_out_is_refused():
    assert whole([block(1, 2, "paragraph"), block(3, 3, "note")], 3)
    assert not whole([block(1, 1, "paragraph"), block(3, 3, "note")], 3)
    assert not whole([block(1, 2, "paragraph"), block(2, 3, "note")], 3)
    assert not whole([block(1, 2, "paragraph")], 3)


def test_a_list_is_entries_with_its_headings_between_them():
    lines = [
        line(1, "1883 (Contested).", "entry", indent=6.0, short=6.0),
        line(2, "John Barber, Nonconformist 211"),
        line(3, "Rev. Robert Shenton, Noncon-", "table"),
        line(4, "formist 188", "table"),
        line(5, "Not elected.", "entry", indent=6.0, short=6.0),
        line(6, "Joab Hallam, Churchman 150"),
    ]
    merge(
        lines,
        [
            block(1, 1, "section_heading"),
            block(2, 2, "list"),
            block(3, 4, "list"),
            block(5, 5, "section_heading"),
            block(6, 6, "list"),
        ],
    )
    assert labels(lines) == ["sub_heading", "entry", "entry", "entry", "sub_heading", "entry"]
    assert [ln.starts for ln in lines[1:]] == [True, True, False, True, True]


def test_lists_side_by_side_are_a_picture_as_a_whole():
    lines = [line(i, "Thos. Hall, farmer. Wm. Bocking, miner.", "table" if i < 5 else "body", why=SIDE) for i in range(1, 8)]
    merge(lines, [block(i, i, "list") for i in range(1, 8)])
    assert labels(lines) == ["table"] * 7


def test_notes_and_page_numbers_stay_what_the_rules_say():
    lines = [line(1, "24", "page_number"), line(2, "The text goes on."), line(3, "1 See the history.", "footnote")]
    merge(lines, [block(1, 2, "paragraph"), block(3, 3, "list")])
    assert labels(lines) == ["page_number", "body", "footnote"]


def test_words_called_furniture_by_mistake_are_kept():
    lines = [line(1, "The text goes on."), line(2, "nechmus")]
    merge(lines, [block(1, 1, "paragraph"), block(2, 2, "furniture")])
    assert labels(lines) == ["body", "body"]


def test_prose_in_a_narrow_column_is_not_verse():
    lines = [
        line(i, t) for i, t in enumerate(("O Adonai, et dux domus", "israel, qui Moysi in igne", "flammae rubi apparuisti"), 1)
    ]
    merge(lines, [block(1, 3, "verse")])
    assert labels(lines) == ["body"] * 3


def test_numbered_remarks_stay_paragraphs():
    lines = [line(i, "1. A remark that runs on for several lines") for i in range(1, 11)]
    merge(lines, [block(1, 5, "list"), block(6, 10, "list")])
    assert labels(lines) == ["body"] * 10


def test_a_dedication_keeps_its_lines():
    words = ("TO THE", "VENERATED MEMORY", "OF THE COUNT", "SPIRITUAL COMBAT")
    lines = [line(i, t, indent=8.0, short=8.2) for i, t in enumerate(words, 1)]
    merge(lines, [block(1, 4, "chapter_heading")])
    assert labels(lines) == ["inscription"] * 4


def test_a_heading_in_its_own_right_is_not_joined_to_the_one_above():
    lines = [
        line(1, "LENT", "section_heading", indent=9.0, short=9.0),
        line(2, "48 Audi benigne Conditor", "sub_heading", indent=6.0, short=6.0),
    ]
    merge(lines, [block(1, 2, "chapter_heading")])
    assert labels(lines) == ["section_heading", "sub_heading"]
