"""Rules the project set itself."""

from __future__ import annotations

import ast
import tomllib
from importlib import metadata
from pathlib import Path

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
