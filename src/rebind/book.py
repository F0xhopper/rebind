"""The book folder: everything Rebind knows about one book, on disk, with stages that can be resumed.

The folder is the truth. The jobs database could be thrown away and rebuilt from it.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
import time
import tomllib
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    "details": {
        "title": "",
        "subtitle": "",
        "author": "",
        "translator": "",
        "editor": "",
        "publisher": "",
        "place": "",
        "year": "",
        "language": "en",
        "confirmed": False,
        "from": [],
    },
    "source": {"type": "", "ref": "", "url": "", "rights": "", "name": ""},
    "settings": {"quality": "standard", "checker": "auto", "print": "auto", "long_s": "modern", "pages": "", "cap_usd": 0.0},
    "cover": {"style": "type", "page": 0, "title_cover": "", "colour": ""},
}


def write_atomic(path: Path, data: bytes | str) -> None:
    """Write so that a crash leaves either the old file or the new one, never half of either."""
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = data.encode("utf-8") if isinstance(data, str) else data
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def toml_value(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, list):
        return "[" + ", ".join(toml_value(x) for x in v) + "]"
    return json.dumps(str(v), ensure_ascii=False)


def digest(*parts: Any) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


class Book:
    def __init__(self, root: Path):
        self.root = Path(root)
        self._lock = threading.RLock()
        self.config = json.loads(json.dumps(DEFAULTS))
        if (self.root / "book.toml").exists():
            saved = tomllib.loads((self.root / "book.toml").read_text(encoding="utf-8"))
            for section, values in saved.items():
                self.config.setdefault(section, {}).update(values)

    @classmethod
    def create(cls, root: Path) -> Book:
        root.mkdir(parents=True, exist_ok=True)
        book = cls(root)
        book.save()
        return book

    @property
    def id(self) -> str:
        return self.root.name

    @property
    def details(self) -> dict:
        return self.config["details"]

    @property
    def settings(self) -> dict:
        return self.config["settings"]

    def save(self) -> None:
        out = ["# Settings for this book. Edit freely; the next build picks the changes up.\n"]
        for section, values in self.config.items():
            out.append(f"\n[{section}]\n")
            out += [f"{k} = {toml_value(v)}\n" for k, v in values.items()]
        write_atomic(self.root / "book.toml", "".join(out))

    # files

    def path(self, *parts: str) -> Path:
        return self.root.joinpath(*parts)

    def read_json(self, *parts: str, default: Any = None) -> Any:
        p = self.path(*parts)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default

    def write_json(self, data: Any, *parts: str) -> None:
        write_atomic(self.path(*parts), json.dumps(data, ensure_ascii=False, indent=1))

    # pages

    @property
    def pages(self) -> list[dict]:
        """One entry per page image: n, file, width, height, kind, label, rights to be in the book."""
        return self.read_json("pages", "pages.json", default=[])

    def save_pages(self, pages: list[dict]) -> None:
        self.write_json(pages, "pages", "pages.json")

    def image(self, n: int) -> Path:
        return self.path("pages", f"{n:04d}.jpg")

    def reading(self, role: str, n: int) -> dict | None:
        return self.read_json("readings", role, f"{n:04d}.json")

    def save_reading(self, role: str, n: int, reading: dict) -> None:
        self.write_json(reading, "readings", role, f"{n:04d}.json")

    # stages

    def done(self, stage: str, key: str) -> bool:
        m = self.read_json("stages", f"{stage}.json")
        return bool(m and m["key"] == key)

    def mark(self, stage: str, key: str, **extra: Any) -> None:
        self.write_json({"key": key, "at": time.time(), **extra}, "stages", f"{stage}.json")

    # events and money

    def event(self, kind: str, **data: Any) -> dict:
        """Append a numbered event. Readers resume from the last number they saw."""
        with self._lock:
            p = self.path("events.jsonl")
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "a+b") as f:
                f.seek(0)
                n = sum(1 for _ in f) + 1 if not hasattr(self, "_n") else self._n + 1
                self._n = n
                e = {"n": n, "at": round(time.time(), 3), "kind": kind, **data}
                f.write((json.dumps(e, ensure_ascii=False) + "\n").encode())
            return e

    def events(self, after: int = 0) -> list[dict]:
        p = self.path("events.jsonl")
        if not p.exists():
            return []
        out = []
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue  # a line cut short by a crash
            if e["n"] > after:
                out.append(e)
        return out

    def spend(self, usd: float, engine: str, what: str, **extra: Any) -> None:
        with self._lock:
            with open(self.path("spend.jsonl"), "a", encoding="utf-8") as f:
                f.write(
                    json.dumps({"at": round(time.time(), 3), "usd": round(usd, 7), "engine": engine, "what": what, **extra})
                    + "\n"
                )

    def spent(self) -> float:
        p = self.path("spend.jsonl")
        if not p.exists():
            return 0.0
        return round(sum(json.loads(x)["usd"] for x in p.read_text(encoding="utf-8").splitlines() if x.strip()), 6)
