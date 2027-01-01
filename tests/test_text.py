"""Words, quotes, hyphens, titles and alignment."""

from __future__ import annotations

import anthropic
import httpx
import pytest

from rebind.context import Limiter
from rebind.cover import short_title
from rebind.engines.claude import classify
from rebind.epub.write import file_as
from rebind.errors import ProviderCredit, ProviderDown
from rebind.reconcile.align import align
from rebind.structure.typography import title_case, typeset
from rebind.text import parse_line


def words(text):
    return [{"t": w} for w in text.split()]


def joined(tokens):
    return "".join((" " if t["sp"] else "") + t["t"] for t in tokens)


@pytest.mark.parametrize(
    "raw,want",
    [
        ('He said, "Go ; now !" and went', "He said, “Go; now!” and went"),
        ('" Here is a man " he said', "“Here is a man” he said"),
        ("'Tis the dog's bone", "’Tis the dog’s bone"),
        ("'Well,' she said", "‘Well,’ she said"),
        ("a word -- and another", "a word—and another"),
        ("ﬁnd the ſame ﬂoor", "find the same floor"),
        ('"One," he said. "Two."', "“One,” he said. “Two.”"),
    ],
)
def test_typesetting(raw, want):
    assert joined(typeset(words(raw))) == want


def test_reading_a_line():
    t = parse_line("He read _The Times_ daily.^3 And so* on")
    assert [x.get("t") or x["ref"] for x in t] == ["He", "read", "The", "Times", "daily.", "3", "And", "so", "*", "on"]
    assert [x.get("i") for x in t[:5]] == [False, False, True, True, False]
    assert [x["t"] for x in parse_line("snake_case stays")] == ["snakecase", "stays"]


def test_titles():
    assert title_case("THE LIFE OF ST. FRANCIS") == "The Life of St. Francis"
    assert title_case("CHAPTER XIV") == "Chapter XIV"
    assert title_case("G. K. CHESTERTON") == "G. K. Chesterton"
    assert title_case("LE JONGLEUR DE DIEU") == "Le Jongleur de Dieu"
    assert short_title("The History of the Decline and Fall: a new edition") == (
        "The History of the Decline and Fall",
        "a new edition",
    )
    assert short_title("St. Francis of Assisi") == ("St. Francis of Assisi", "")
    assert len(short_title("A " + "very " * 60 + "long title")[0]) <= 71
    assert (
        file_as("G. K. Chesterton") == "Chesterton, G. K."
        and file_as("Francis de Sales") == "de Sales, Francis"
        and file_as("Thomas of Celano") == "Thomas of Celano"
    )


def second(*lines):
    out = []
    for i, text in enumerate(lines):
        ws = [
            {"text": w, "box": [100 + 90 * j, 100 + 50 * i, 180 + 90 * j, 140 + 50 * i], "conf": 1.0}
            for j, w in enumerate(text.split())
        ]
        out.append({"id": f"l{i}", "words": ws, "box": [100, 100 + 50 * i, ws[-1]["box"][2], 140 + 50 * i]})
    return {"lines": out}


def test_alignment_gives_places_and_finds_differences():
    r = align("the quick brown fox\njumped over the dog", second("the quick hrown fox", "jumped over the dog"))
    assert [(d["first"], d["second"], d["kind"]) for d in r["diffs"]] == [(["brown"], ["hrown"], "word")]
    assert r["lines"][0]["tokens"][2]["box"] == [280, 100, 360, 140] and r["lines"][1]["box"][1] == 150


def test_a_missing_line_and_an_invented_one():
    r = align(
        "one two three four five\neleven twelve thirteen fourteen",
        second("one two three four five", "six seven eight nine ten", "eleven twelve thirteen fourteen"),
    )
    assert [d["kind"] for d in r["diffs"]] == ["missing"] and r["diffs"][0]["box"][1] == 150
    r = align(
        "one two three four five\nsix seven eight nine ten\neleven twelve", second("one two three four five", "eleven twelve")
    )
    assert [d["kind"] for d in r["diffs"]] == ["unsupported"]


def test_notes_read_in_another_order_are_not_differences():
    a = "first body line here\nalpha beta gamma delta epsilon\none two three four five six"
    r = align(a, second("first body line here", "one two three four five six", "alpha beta gamma delta epsilon"))
    assert r["diffs"] == [] and r["moved"]


def error(status, body):
    req = httpx.Request("POST", "https://x")
    return anthropic.APIStatusError(body, response=httpx.Response(status, request=req, headers={"retry-after": "0"}), body=None)


def test_no_credit_is_never_retried_and_a_busy_server_is():
    calls = []

    def fail(e):
        calls.append(1)
        raise e

    lim = Limiter("X", 2, tries=3)
    with pytest.raises(ProviderCredit):
        lim.call(lambda: fail(error(400, "Your credit balance is too low")), classify)
    assert len(calls) == 1
    with pytest.raises(ProviderDown):
        lim.call(lambda: fail(error(529, "overloaded")), classify)
    assert len(calls) == 4
    with pytest.raises(anthropic.APIStatusError):
        lim.call(lambda: fail(error(400, "bad image")), classify)
    assert len(calls) == 5
