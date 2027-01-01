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
