"""Rules that look at several lines together: column order, verse, lists, pictures in a row."""

from __future__ import annotations

from typing import Any

from rebind.structure.measure import Line


def line(ident, box, text="", **more):
    return Line(1, str(ident), [], list(box), text=text, **more)


def words(ident, y, *placed, tall=30):
    """A line whose words stand at the given places."""
    tokens = [{"t": t, "box": [x, y, x + 12 * len(t), y + tall]} for x, t in placed]
    box = [tokens[0]["box"][0], y, tokens[-1]["box"][2], y + tall]
    return Line(1, str(ident), tokens, box, text=" ".join(t for _, t in placed))


def four_parts(top_left, bottom_left, top_right, bottom_right):
    """Two columns with a picture across both; each part is its first and last line."""
    place = {"tl": (1, 50, 100), "bl": (1, 50, 900), "tr": (2, 550, 100), "br": (2, 550, 900)}
    parts = {}
    for name, texts in zip(place, (top_left, bottom_left, top_right, bottom_right), strict=True):
        col, x, y = place[name]
        parts[name] = [
            line(f"{name}{i}", [x, y + 40 * i, x + 400, y + 40 * i + 30], t, col=col, indent=1.0 if t[:1] == "¶" else 0.0)
            for i, t in enumerate(texts)
        ]
    return parts


def read_order(parts, given):
    from rebind.structure.passages import in_order

    pages = {1: [ln for name in given for ln in parts[name]]}
    in_order(pages, {1: [[100, 300, 900, 850]]}, {1: 500.0}, {1: {"width": 1000}})
    return [ln.id[:2] for ln in pages[1] if ln.id.endswith("0")]


def test_columns_past_a_picture_follow_the_sentence():
    a, b, c, d = (
        ["He went up", "to the old"],
        ["mill by the", "river and sat."],
        ["He rested there", "and then went"],
        ["home", "again."],
    )
    down = four_parts(a, b, c, d)  # the left column carries on below the picture
    for given in (["tl", "tr", "bl", "br"], ["tl", "bl", "tr", "br"]):
        assert read_order(down, given) == ["tl", "bl", "tr", "br"]
    across = four_parts(a, c, b, d)  # the text above the picture is read first, both columns of it
    for given in (["tl", "tr", "bl", "br"], ["tl", "bl", "tr", "br"]):
        assert read_order(across, given) == ["tl", "tr", "bl", "br"]


def test_columns_stay_as_read_when_the_text_does_not_say():
    whole = four_parts(["One.", "Two."], ["Three.", "Four."], ["Five.", "Six."], ["Seven.", "Eight."])
    for given in (["tl", "tr", "bl", "br"], ["tl", "bl", "tr", "br"]):
        assert read_order(whole, given) == given


def test_verse_is_known_by_its_passage_and_prose_is_not():
    from rebind.structure.passages import TURN, verses

    def page(rows):
        return [
            line(i, [50, 40 * i, 800 - 30 * short, 40 * i + 30], t, short=float(short), col=1)
            for i, (t, short) in enumerate(rows)
        ]

    poem = page(
        [
            ("I come to where the old Corn Mill", 4),
            ("Cast its long shadows down the", 0),
            ("hill;", 20),
            ("Through the rent sails the moonbeams", 3),
            ("Fell on the silent waters", 5),
            ("(And lit the broken wheel", 6),
            ("That turned no more.)", 9),
        ]
    )
    verses({1: poem})
    assert all(ln.label == "verse" for ln in poem) and [ln.why == TURN for ln in poem] == [
        False,
        False,
        True,
        False,
        False,
        False,
        False,
    ]
    prose = page([("He came to the village and", 0), ("found it empty. Nobody had", 0), ("lived there for years.", 8)] * 3)
    verses({1: prose})
    assert all(ln.label == "body" for ln in prose)


def test_a_ditto_mark_or_a_year_opens_a_new_entry():
    from rebind.structure.passages import CARRIES_ON, entries

    rows = [
        (20, "1882—June 6th, Francis Garlick killed by fall-"),
        (60, "ing down cellar steps."),
        (50, "„ June 6th, James Lomas crushed to"),
        (60, "death by waggons."),
        (50, "„ Aug. 4th, Thomas Hawley found dead."),
        *[(20, f"188{c}—John Judson.") for c in range(3, 8)],
    ]
    lines = [line(i, [x, 40 * i, 700, 40 * i + 30], t) for i, (x, t) in enumerate(rows)]
    entries({1: lines})
    assert all(ln.label == "entry" for ln in lines)
    assert [ln.why == CARRIES_ON for ln in lines[:5]] == [False, True, False, True, False]


def test_a_chapter_number_is_no_list_entry():
    from rebind.structure.passages import entry_at

    assert entry_at([line(0, [300, 0, 500, 30], "CHAPTER XI.", caps=True)], 0) == (0, False)
    assert entry_at([line(0, [300, 0, 500, 30], "Chapter XXI.")], 0) == (0, False)


NAMES = ["Ashton", "Hallam", "Bocking", "Cooper", "Howe", "Downing", "Evans", "Middleton", "Maltby", "Hill"]


def side(y0=0, x0=50):
    return [
        words(f"n{i}", y0 + 40 * i, (x0, "John"), (x0 + 60, n), (x0 + 400, "Robert"), (x0 + 490, n)) for i, n in enumerate(NAMES)
    ]


def prose(y0, n=6):
    text = "though nearly a century has passed since then and the men of this place remain as they were before".split()
    out = []
    for i in range(n):
        x, placed = 50, []
        for k in range(8):
            w = text[(i * 5 + k) % len(text)]
            placed.append((x, w))
            x += 12 * len(w) + 14
        out.append(words(f"p{y0}{i}", y0 + 40 * i, *placed))
    return out


def test_two_lists_side_by_side_are_kept_as_printed_and_prose_is_left_alone():
    from rebind.structure.label import side_by_side

    before, lists, after = prose(0), side(240), prose(640)
    side_by_side([*before, *lists, *after])
    assert all(ln.label == "table" for ln in lists)
    assert all(ln.label == "body" for ln in [*before, *after])


def test_a_list_ends_where_the_text_goes_back_up_the_page():
    from rebind.structure.label import jumps, side_by_side

    left, right = side(1000), side(0, x0=1000)
    assert jumps(left[-1], right[0]) and not jumps(left[0], left[1])
    side_by_side([*left, *right])
    assert all(ln.label == "table" for ln in [*left, *right])


def scan(path, draw_on, size=(1200, 1600)):
    import numpy as np
    from PIL import Image, ImageDraw

    im = Image.fromarray(np.full((size[1], size[0]), 240, dtype="uint8"))
    draw_on(ImageDraw.Draw(im))
    im.save(path)
    return path


def test_portraits_in_a_row_are_found_one_by_one(tmp_path):
    from rebind.structure.pictures import find, in_rows

    def draw(d):
        for x in (100, 480, 860):
            d.rectangle([x, 500, x + 260, 900], fill=70)

    found = find(scan(tmp_path / "p.png", draw), [line(0, [100, 100, 1100, 130], "words")], 40)
    assert len(found) == 3 and [len(r) for r in in_rows(found)] == [3]


def test_a_shadow_at_the_edge_of_a_page_is_no_picture(tmp_path):
    def draw(d):
        for k in range(400):
            d.line([1200 - k, 900, 1200 - k, 1600], fill=int(195 + 45 * k / 400))

    from rebind.structure.pictures import find

    lines = [line(i, [100, 100 + 40 * i, 1000, 130 + 40 * i], "words") for i in range(30)]
    assert find(scan(tmp_path / "p.png", draw), lines, 40) == []


def test_a_caption_across_several_pictures_is_shared_out():
    from rebind.structure.assemble import captions_for

    boxes = [[100, 500, 360, 900], [480, 500, 740, 900], [860, 500, 1120, 900]]
    names = words("a", 920, (140, "W."), (180, "BRADWELL,"), (520, "T."), (560, "BRADWELL,"), (900, "J."), (940, "DAKIN,"))
    dates = words("b", 960, (150, "1881-93."), (530, "1872-77."), (910, "1874-93."))
    names.label = dates.label = "caption"
    _, texts = captions_for(boxes, [names, dates])
    assert [texts[tuple(b)] for b in boxes] == ["W. BRADWELL, 1881-93.", "T. BRADWELL, 1872-77.", "J. DAKIN, 1874-93."]
    one = words(
        "c", 920, (300, "The"), (350, "old"), (400, "chapel"), (600, "and"), (700, "the"), (800, "school"), (950, "beside")
    )
    one.label = "caption"
    _, texts = captions_for(boxes, [one])
    assert set(texts.values()) == {"The old chapel and the school beside"}


def test_a_map_is_a_picture_and_a_list_of_short_names_is_not():
    from rebind.structure.assemble import scattered

    spots = [line(i, [(i * 397) % 1800, 90 * i, (i * 397) % 1800 + 80, 90 * i + 30], "1·043") for i in range(40)]
    assert scattered(spots)
    assert not scattered([line(i, [50, 40 * i, 200, 40 * i + 30], "John Hill.") for i in range(40)])


def test_a_sign_run_into_the_next_word_is_set_free_only_when_a_note_waits():
    from rebind.structure.assemble import free_signs

    def page(note):
        return [
            Line(1, "a", [{"t": "see"}, {"t": "§Mere’s"}], [0, 0, 9, 9]),
            Line(1, "n", [{"ref": note}, {"t": "Note."}], [0, 90, 9, 99], label="footnote"),
        ]

    lines = page("§")
    free_signs(lines)
    assert lines[0].tokens == [{"t": "see"}, {"ref": "§"}, {"t": "Mere’s"}]
    lines = page("†")
    free_signs(lines)
    assert lines[0].tokens[1] == {"t": "§Mere’s"}


def test_two_pieces_of_one_row_are_put_back_together():
    from rebind.reconcile.settle import one_row

    def piece(ident, x, t, row, y=0):
        box = [x, y, x + 200, y + 30]
        return {"id": ident, "box": box, "tokens": [{"t": t, "box": box, "line": row}]}

    joined = one_row([piece("l1", 300, "right", 4), piece("l2", 0, "left", 4)])
    assert [[t["t"] for t in ln["tokens"]] for ln in joined] == [["left", "right"]]
    assert len(one_row([piece("l1", 300, "right", 4), piece("l2", 0, "left", 5, y=40)])) == 2


def test_worn_words_are_judged_by_the_words_of_the_book():
    import collections

    from rebind.reconcile.settle import worn_words

    parts = collections.Counter({"would": 300, "peak": 90, "weaver": 8, "current": 5, "torrent": 5})
    assert worn_words(["would"], ["woald"], parts)
    assert worn_words(["Peak."], ["Feak."], parts)
    assert not worn_words(["current"], ["torrent"], parts)  # two real words
    assert not worn_words(["would"], [], parts)


def test_likely_mistakes_come_first_in_the_review():
    from rebind.report.data import CHANGED, KEPT_WORD, PASSAGE, STRUCTURE, UNSEEN, order

    assert order({"kind": "word", "answer": "neither"}) == CHANGED
    assert order({"kind": "garbled", "answer": "first"}) == PASSAGE
    assert order({"kind": "word", "unasked": True}) == UNSEEN
    assert order({"kind": "word", "answer": "neither", "worn": "woald"}) == KEPT_WORD
    assert CHANGED < PASSAGE < UNSEEN < KEPT_WORD < STRUCTURE


def test_a_long_contents_page_shows_the_chapters_and_the_menu_keeps_the_rest():
    from types import SimpleNamespace

    from rebind.epub.write import Writer

    def nav(n):
        toc = [(1, "Chapter I", "a.xhtml"), *[(2, f"Part {i}", f"a.xhtml#p{i}") for i in range(n)]]
        w: Any = SimpleNamespace(toc=toc, pages=[], page=lambda title, body, lang: body)
        w.tree = lambda: Writer.tree(w)
        return Writer.nav(w, "a", False)

    assert nav(70).count('<ol hidden="hidden"><li>') >= 1 and nav(70).count("Part ") == 70
    assert '<ol hidden="hidden">' not in nav(5).split("</nav>")[0]


def test_words_from_another_part_of_the_page_are_not_put_into_a_sentence():
    from rebind.reconcile.settle import elsewhere

    lines = [{"box": [50, 100 + 40 * i, 450, 130 + 40 * i]} for i in range(4)]
    assert elsewhere(lines, {"kind": "word", "after": [1, 5], "box": [60, 900, 160, 930]})
    assert not elsewhere(lines, {"kind": "word", "after": [1, 5], "box": [400, 140, 450, 170]})
    assert not elsewhere(lines, {"kind": "word", "after": [1, 5], "box": [50, 180, 90, 210]})  # opens the next line


def test_a_short_pair_of_lists_counts_on_a_page_that_has_a_long_one():
    from rebind.structure.label import side_by_side

    def titled():
        return line("h", [300, 500, 500, 530], "Third Class:", label="sub_heading")

    long, few = side(0), side(600)[:5]
    side_by_side([*long, titled(), *few])
    assert all(ln.label == "table" for ln in [*long, *few])
    alone = side(0)[:5]
    side_by_side(alone)
    assert all(ln.label == "body" for ln in alone)


def test_bold_lines_in_the_middle_are_headings_however_tight_the_space():
    from rebind.structure.label import guess_after, settled

    above = line("a", [50, 0, 800, 30], "the end of a paragraph.", col=1)
    head = line("b", [300, 40, 500, 70], "Cresswell.", col=1, weight=1.5, indent=7.8, short=8.0, gap=0.9)
    assert guess_after(head, above) == "section_heading"
    plain = line("c", [300, 40, 500, 70], "Cresswell.", col=1, weight=1.0, indent=7.8, short=8.0, gap=0.9)
    assert guess_after(plain, above) != "section_heading"
    under = line("d", [300, 40, 500, 70], "Preacher 63 Years.", col=1, weight=1.5, indent=7.8, short=8.0, gap=0.9)
    assert guess_after(under, line("e", [300, 0, 500, 30], "REV. R. SHENTON.", col=1, label="caption")) == "caption"
    first = line("f", [200, 0, 600, 30], "Ancient Barrows Explored: Human", col=1, weight=1.5, label="section_heading")
    rest = line("g", [300, 40, 500, 70], "Remains Found.", col=1, weight=1.5, label="section_heading", gap=1.1)
    settled([first, rest])
    assert rest.label == "heading_continued"


def test_a_line_hanging_into_the_gutter_stays_in_its_column():
    from rebind.structure.measure import set_columns

    lines = [line(0, [980, 0, 1861, 40]), line(1, [60, 0, 930, 40]), line(2, [300, 0, 1600, 40])]
    set_columns(lines, 1010.0)
    assert [ln.col for ln in lines] == [2, 1, 0]
