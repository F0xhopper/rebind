"""Keep the books on this computer as they are now, and show every word and block that a change to the code alters.

    python tools/compare_books.py save
    python tools/compare_books.py compare [book ...]

Works on copies, spends nothing, and leaves the books themselves alone. Run 'save' again once the changes shown are right.
"""

from __future__ import annotations

import concurrent.futures as cf
import difflib
import json
import shutil
import sys
import tempfile
from pathlib import Path

from rebind.book import Book
from rebind.context import Context
from rebind.proof import page_texts
from rebind.reconcile.settle import settle
from rebind.structure.assemble import assemble
from rebind.structure.label import label

WORK = Path("work")
KEPT = WORK / ".kept"


def texts(name: str) -> dict[str, str]:
    """The finished text by page, made afresh from what has been read and decided."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / name
        root.mkdir()
        for p in (WORK / name).iterdir():  # the scans are only read, so a link will do
            if p.name in ("pages", "readings"):
                shutil.copytree(p, root / p.name, copy_function=lambda a, b: Path(b).symlink_to(Path(a).resolve()))
            elif p.is_dir() and p.name not in ("out", "source", "cover"):
                shutil.copytree(p, root / p.name)
            elif p.is_file():
                shutil.copy(p, root / p.name)
        book = Book(root)
        ctx = Context(book, 99, free=True)
        settle(book, ctx)
        label(book, ctx)
        return {str(n): t for n, t in page_texts(assemble(book).result).items()}


def main() -> None:
    what, names = sys.argv[1], sys.argv[2:] or sorted(p.parent.name for p in WORK.glob("*/book.json"))
    with cf.ProcessPoolExecutor(4) as pool:
        for name, now in zip(names, pool.map(texts, names), strict=True):
            kept = KEPT / f"{name}.json"
            if what == "save":
                KEPT.mkdir(exist_ok=True)
                kept.write_text(json.dumps(now, ensure_ascii=False, indent=1))
                print(f"{name}: {len(now)} pages kept")
                continue
            before = json.loads(kept.read_text())
            changed = [n for n in before.keys() | now.keys() if before.get(n, "") != now.get(n, "")]
            print(f"## {name}: {len(changed)} of {len(before)} pages changed")
            for n in sorted(changed, key=int):
                for row in difflib.unified_diff(before.get(n, "").split("\n"), now.get(n, "").split("\n"), lineterm="", n=0):
                    if row[:2] not in ("--", "++", "@@"):
                        print(f"  {n:>4} {row[:170]}")


if __name__ == "__main__":
    main()
