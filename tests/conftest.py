"""A small printed book, drawn here, whose every word and its place is known. No test uses the network or a paid service."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
os.environ.pop("REBIND_TOKEN", None)

import fake  # noqa: E402


@pytest.fixture
def work(tmp_path: Path) -> Path:
    return tmp_path / "work"


@pytest.fixture(scope="session")
def scans(tmp_path_factory) -> Path:
    """A folder of page images."""
    return fake.draw(tmp_path_factory.mktemp("scans"))


@pytest.fixture
def engines(monkeypatch):
    """Claude and Kraken, replaced by readers that know the answer and can be told to fail."""
    return fake.install(monkeypatch.setattr)
