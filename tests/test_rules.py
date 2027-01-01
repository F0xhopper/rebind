"""Rules the project set itself."""

from __future__ import annotations

import ast
import tomllib
from importlib import metadata
from pathlib import Path

import fake

SRC = Path(__file__).parents[1] / "src" / "rebind"
FORBIDDEN = {"ebooklib", "fitz", "pymupdf", "se", "calibre", "pytesseract", "ghostscript"}


def test_no_copyleft_library_is_imported():
    for f in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom) and not node.level
                else []
            )
            assert not {n.split(".")[0].lower() for n in names} & FORBIDDEN, f


def test_no_declared_dependency_is_gpl():
    deps = tomllib.loads((SRC.parents[1] / "pyproject.toml").read_text())["project"]["dependencies"]
    for d in deps:
        name = d.split(">")[0].split("=")[0].strip()
        m = metadata.metadata(name)
        text = " ".join(
            [
                m.get("License") or "",
                m.get("License-Expression") or "",
                *(c for c in m.get_all("Classifier") or [] if c.startswith("License")),
            ]
        )
        assert "GPL" not in text.replace("LGPL", ""), f"{name}: {text[:200]}"


def test_stages_do_not_know_about_the_api_or_the_worker():
    for part in ("ingest", "engines", "reconcile", "structure", "epub", "report", "cover"):
        for f in (SRC / part).rglob("*.py"):
            text = f.read_text(encoding="utf-8")
            assert "jobs" not in text.split('"""')[2:3].__str__() or "from ..jobs" not in text, f
            assert "from ..api" not in text and "from ..jobs" not in text and "fastapi" not in text, f


def test_the_macs_figures_and_lookalike_letters_are_tidied():
    from rebind.engines.apple import tidy

    assert [tidy(w) for w in ("I2б", "ı07", "IЗ4,", "Тhе", "and", "II", "I")] == ["126", "107", "134,", "The", "and", "II", "I"]


def test_the_macs_recogniser_reads_a_drawn_page(scans):
    import pytest

    from rebind.engines import apple

    if apple.ready():
        pytest.skip("only on a Mac")
    page = sorted(scans.glob("*.png"))[2]
    got = apple.read_page(page)
    want = [w for ln in fake.PAGES[2]["lines"] for w, _ in fake.boxes(ln)]
    words = [w["text"] for ln in got["lines"] for w in ln["words"]]
    assert len(set(want) & set(words)) > 0.8 * len(set(want))


def test_a_catchword_above_the_notes_is_found():
    from rebind.structure.label import catchwords
    from rebind.structure.measure import Line

    def ln(page, text, indent=0.0, short=0.0):
        return Line(page, text[:4], [{"t": text}], [0, 0, 10, 10], text=text, indent=indent, short=short)

    one = [ln(1, "a line of the text that goes on"), ln(1, "vul-", 24, 0.1), ln(1, "a note below it")]
    two = [ln(2, "vulgar; and so it went on"), ln(2, "and", 24, 0.1)]
    catchwords({1: one, 2: two})
    assert [x.label for x in one + two] == ["body", "catchword", "body", "body", "body"]


def test_old_print_rules_choose_the_real_word():
    import collections

    from rebind.reconcile.settle import rule

    def ask(a, b, old=True):
        d = {"kind": "word", "first": [a], "second": [b]}
        return rule(d, collections.Counter(), old), d.get("answer")

    assert ask("idlenefs", "idleness") == ("rule", "second")
    assert ask("ſhall", "fhall") == ("rule", "first")
    assert ask("like", "lihe") == ("rule", None)
    assert ask("found", "sound")[0] == "ask"  # both are words: look
    assert ask("like", "lake")[0] == "ask"
    assert ask("conversation", "conversaticn", old=False) == ("rule", None)
    assert ask("son", "sun", old=False)[0] == "ask"


def two_columns() -> dict:
    """A page as a checker sees it: two columns of thirty lines under a heading that runs across."""
    lines = [{"words": [{"text": "heading", "box": [300, 50, 900, 90], "conf": 1}], "box": [300, 50, 900, 90]}]
    for i in range(30):
        for x in (100, 640):
            words = [
                {"text": f"w{i}", "box": [x + 90 * k, 150 + 40 * i, x + 90 * k + 80, 180 + 40 * i], "conf": 1} for k in range(5)
            ]
            lines.append({"words": words, "box": [x, 150 + 40 * i, x + 440, 180 + 40 * i]})
    return {"lines": lines}


def test_two_columns_are_found_and_put_in_order():
    from rebind.engines.rapid import by_columns
    from rebind.structure.measure import Line, find_gutter, set_columns

    page = two_columns()
    gutter = find_gutter(page, 1200)
    assert gutter and 540 < gutter < 640
    ordered = by_columns(page["lines"])
    assert [ln["box"][0] for ln in ordered] == [300] + [100] * 30 + [640] * 30
    lines = [Line(1, str(i), [], ln["box"]) for i, ln in enumerate(ordered)]
    set_columns(lines, gutter)
    assert [ln.col for ln in lines] == [0] + [1] * 30 + [2] * 30
    one = {
        "lines": [
            {
                "words": [
                    {"text": "word", "box": [100 + 95 * k + 7 * i % 60, 40 * i, 190 + 95 * k + 7 * i % 60, 40 * i + 30]}
                    for k in range(10)
                ]
            }
            for i in range(30)
        ]
    }
    assert find_gutter(one, 1200) is None


def test_a_picture_among_the_text_is_found(tmp_path):
    from PIL import Image, ImageDraw

    from rebind.structure.measure import Line
    from rebind.structure.pictures import find

    im = Image.new("L", (1200, 1600), 240)
    draw = ImageDraw.Draw(im)
    draw.rectangle([300, 500, 900, 1000], fill=90)
    draw.line([200, 1300, 1000, 1300], fill=0, width=4)  # a rule is not a picture
    im.save(tmp_path / "p.png")
    lines = [Line(1, "a", [], [100, y, 1100, y + 30]) for y in (100, 140, 180, 1100, 1140, 1180, 1500)]
    (box,) = find(tmp_path / "p.png", lines, 40, None)
    assert all(abs(a - b) < 30 for a, b in zip(box, (300, 500, 900, 1000), strict=True))


def test_a_word_either_checker_saw_is_agreed():
    from rebind.reconcile.settle import compare

    def checker(text):
        return {
            "lines": [
                {
                    "id": "l0",
                    "box": [0, 0, 500, 20],
                    "words": [{"text": w, "box": [50 * i, 0, 50 * i + 40, 20], "conf": 1} for i, w in enumerate(text.split())],
                }
            ]
        }

    both = compare(
        "the quick brown fox jumps over", [checker("the quick brcwn fox jumps over"), checker("tlie quick brown fox jumps ovcr")]
    )
    assert both["diffs"] == [] and both["share"] == 1
    assert [d["first"] for d in compare("the cat", [checker("the eat"), checker("the oat")])["diffs"]] == [["cat"]]


def test_a_mark_at_the_head_of_a_paragraph_is_a_mark():
    from rebind.text import parse_line

    assert parse_line("^hRichard the 3d.")[:2] == [{"ref": "h"}, {"t": "Richard", "i": False}]


def test_a_paragraph_run_together_is_cut_into_its_printed_lines():
    from rebind.reconcile.align import printed_lines

    rows = [
        "the first printed line of a long paragraph that",
        "goes on over a second line and then on to a third",
        "which is the last of them",
    ]
    second = {
        "lines": [
            {
                "id": f"l{i}",
                "box": [0, 40 * i, 900, 40 * i + 30],
                "words": [
                    {"text": w, "box": [60 * k, 40 * i, 60 * k + 50, 40 * i + 30], "conf": 1} for k, w in enumerate(row.split())
                ],
            }
            for i, row in enumerate(rows)
        ]
    }
    lines = printed_lines("A Heading\n" + " ".join(rows), second)
    assert [" ".join(t["t"] for t in ln["tokens"]) for ln in lines] == ["A Heading", *rows]
    assert len({ln["id"] for ln in lines}) == 4


def test_headings_told_apart_by_rules_alone():
    from rebind.structure.label import guess_after
    from rebind.structure.measure import Line

    def line(text, **more):
        ln = Line.__new__(Line)
        base = {
            "text": text,
            "label": "body",
            "col": 0,
            "caps": text.isupper(),
            "gap": 1.0,
            "indent": 0.0,
            "short": 0.0,
        }
        for k, v in {**base, **more}.items():
            object.__setattr__(ln, k, v)
        return ln

    top = line("CHAPTER II.", indent=6.8, short=6.7)
    top.label = guess_after(top, None)
    assert top.label == "chapter_heading"  # first on its page, so no space was measured above it
    assert guess_after(line("Some Ancient Customs and Superstitions.", gap=3.0), top) == "heading_continued"
    assert guess_after(line("\"Yes, I will leave my father's halls,", gap=3.0), top) != "heading_continued"


def test_worn_type_keeps_the_real_word_and_says_so():
    import collections

    from rebind.reconcile.settle import rule, worn

    none: collections.Counter[str] = collections.Counter()

    def judged(first, second, answer="second", text=""):
        return worn({"first": [first], "second": second.split(), "answer": answer, "text": text}, none)

    assert judged("moors", "mcors") == "mcors"
    assert judged("represented", "repr sented") == "repr sented"
    assert judged("moors", "doors") == ""  # two real words: the judge decides
    assert judged("moors", "mcors", "first") == ""
    assert judged("Edward", "", "neither", "Johnson") == ""
    assert rule({"kind": "word", "first": ["Hammer"], "second": ["Hanmer"]}, none, False) == "ask"


def test_a_remark_or_a_scrap_is_not_taken_for_print():
    from rebind.reconcile.settle import plausible

    def third(first, second, text):
        return plausible({"first": first.split(), "second": second.split(), "text": text})

    assert third("Shoffold;", "Shefeld:", "Sheffield;")
    assert third("", "m ason.", "mason.")
    assert third("(1894),", ":18?4),", "(1824),")
    assert not third("", "Thom as", "(the marked place isn't in this strip, please send the matching strip)")
    assert not third("hood. But they", "boed.", "hood.")
    assert not third("18[?]1. Sunday", "", "1891. OBADIAH STAFFORD. Stafford Obadiah. — Wesleyan Sunday")
    assert not third("Sluice", "annand NOE", "nothing")


def test_the_judge_never_takes_words_out_or_puts_them_in_twice():
    from rebind.reconcile.settle import deletes, same_place

    assert deletes({"first": ["Smalldale,", "and", "at", "his", "death"], "second": [], "answer": "second"})
    assert deletes({"first": ["Old", "Chapel."], "second": ["Old"], "answer": "second"})
    assert not deletes({"first": ["current"], "second": ["torrent"], "answer": "second"})
    lines = [
        {
            "tokens": [
                {"t": "barn.", "s": "agreed", "box": [10, 50, 60, 70]},
                {"t": "This", "s": "agreed", "box": [80, 50, 120, 70]},
            ]
        }
    ]
    assert same_place({"first": [], "after": [0, 0], "second": ["barn."], "box": [10, 50, 60, 70]}, lines)
    assert not same_place({"first": [], "after": [0, 0], "second": ["door"], "box": [200, 50, 260, 70]}, lines)


def test_words_left_on_both_sides_of_a_match_are_separate_places():
    from rebind.reconcile.align import pieces

    a = [(0, i, {}) for i in range(6)] + [(1, 0, {})]
    assert pieces([0, 1, 4, 5, 6], [], a, []) == [([0, 1], []), ([4, 5], []), ([6], [])]


def test_short_words_in_worn_type_go_by_the_words_of_the_book():
    import collections

    from rebind.reconcile.settle import no_word, worn

    vocab = collections.Counter({"to": 900, "the": 3000, "but": 200, "houses": 12, "like": 30})
    assert no_word("to", "tc", vocab) and no_word("the", "tho", vocab) and no_word("but", "hut", vocab)
    assert not no_word("hut", "but", vocab)
    judged = lambda a, b: worn({"first": [a], "second": [b], "answer": "second", "text": ""}, vocab)  # noqa: E731
    assert judged("houses", "nouses") == "nouses"
    assert judged("meeting", "me ting") == "me ting" and judged("hesitate", "hestitate") == "hestitate"
    assert not no_word("hesitate", "hestitate", vocab)  # perhaps the printer's own slip: not for a rule to settle
    assert judged("like", "lake") == ""  # i does not wear into a: the judge is believed


def test_bold_type_is_told_from_plain(tmp_path):
    from PIL import Image, ImageDraw

    from rebind.structure.measure import Line, weigh

    im = Image.new("L", (900, 900), 235)
    d = ImageDraw.Draw(im)
    lines = []
    for i in range(10):
        box = [50, 40 + 80 * i, 800, 80 + 80 * i]
        for x in range(60, 790, 24):
            d.rectangle([x, box[1] + 5, x + (9 if i == 4 else 5), box[3] - 5], fill=20)
        lines.append(Line(1, f"l{i}", [], box, text="A line of words"))
    im.save(tmp_path / "p.png")
    weigh(tmp_path / "p.png", lines)
    assert [ln.id for ln in lines if ln.bold] == ["l4"]


def test_a_caption_is_found_when_the_columns_come_first():
    from rebind.structure.label import captions
    from rebind.structure.measure import Line

    def line(ident, box, text, **more):
        return Line(1, ident, [], box, text=text, **more)

    column = [line(f"a{i}", [50, 700 + 40 * i, 450, 730 + 40 * i], "plain words running on and on") for i in range(6)]
    under = line("c", [150, 560, 750, 590], "Cottage in Water Lane, where he was born.", indent=3.0, short=3.0)
    captions([*column, under], [[100, 100, 800, 520]])
    assert under.label == "caption" and all(x.label == "body" for x in column)


def test_a_corrected_word_keeps_the_punctuation_round_it():
    from rebind.reconcile.settle import same_edges

    assert same_edges("Seffa.”", "Sessa.") == "Sessa.”"
    assert same_edges("“torrent,”", "current") == "“current,”"
    assert same_edges("(tho", "the") == "(the"


def test_a_list_is_not_taken_for_headings_or_verse():
    from rebind.structure.label import CARRIES_ON, entries
    from rebind.structure.measure import Line

    def page(rows):
        return [Line(1, f"l{i}", [], [x, 40 * i, x + 300, 40 * i + 36], text=t) for i, (x, t) in enumerate(rows)]

    names = page([(20, "Frederick Walter"), (60, "Burnand."), *[(20, f"John Cooper {c}.") for c in "ABCDEF"]])
    entries({1: names})
    assert all(ln.label == "entry" for ln in names) and [ln.why == CARRIES_ON for ln in names[:3]] == [False, True, False]
    cut = page([(20, "1847—J. Lawley, Obadiah O."), (60, "Britain."), *[(20, f"184{c}—John Judson.") for c in range(6)]])
    entries({1: cut})
    assert cut[1].why == CARRIES_ON  # the stop after an initial does not end the entry
    poem = page(
        [(20, "I come to where the old Corn Mill"), (60, "Cast its long shadows down the hill;"), (20, "Through the rent sails,")]
        * 4
    )
    entries({1: poem})
    assert all(ln.label == "body" for ln in poem)
