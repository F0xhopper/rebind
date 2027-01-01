"""EPUBCheck and Calibre. Separate programs, run as such, never part of Rebind."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..errors import BuildInvalid, EngineNotReady
from ..settings import epubcheck, java

FORMATS = {"kindle": ".azw3", "kobo": ".kepub.epub"}


def validate(path: Path) -> dict:
    """{'ran', 'errors', 'warnings', 'messages'}. Errors stop a build; not having the checker does not, but is said."""
    jar, exe = epubcheck(), java()
    if not jar or not exe:
        return {"ran": False, "errors": 0, "warnings": 0, "messages": ["EPUBCheck is not installed. Run `rebind setup`."]}
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp, "r.json")
        r = subprocess.run(
            [exe, "-jar", str(jar), str(path), "--json", str(out), "-q"], capture_output=True, text=True, timeout=300
        )
        if not out.exists():
            return {"ran": False, "errors": 0, "warnings": 0, "messages": [f"EPUBCheck did not run: {r.stderr[-200:]}"]}
        d = json.loads(out.read_text(encoding="utf-8"))
    rows = [
        (
            m["severity"],
            f"{m['ID']}: {m['message'].split('; expected')[0][:300]} ({(m.get('locations') or [{}])[0].get('path', '')}:{(m.get('locations') or [{}])[0].get('line', '')})",
        )
        for m in d["messages"]
    ]
    bad = [t for s, t in rows if s in ("ERROR", "FATAL")]
    return {
        "ran": True,
        "version": d["checker"]["checkerVersion"],
        "errors": len(bad),
        "warnings": sum(s == "WARNING" for s, _ in rows),
        "messages": [f"{s} {t}" for s, t in rows if s != "INFO"][:50],
    }


def must_pass(result: dict) -> None:
    if result["errors"]:
        raise BuildInvalid(
            "The book was built but failed its validity check: " + "; ".join(result["messages"][:3]), messages=result["messages"]
        )


def convert(epub: Path, fmt: str, cover: Path | None = None) -> Path:
    """A Kindle or Kobo copy, by Calibre."""
    exe = shutil.which("ebook-convert")
    if not exe:
        raise EngineNotReady("Calibre is needed for Kindle and Kobo files. Install it from calibre-ebook.com.")
    dest = epub.with_name(epub.name.removesuffix(".kindle.epub").removesuffix(".epub") + FORMATS[fmt])
    args = [exe, str(epub), str(dest)]
    if fmt == "kindle":
        args += ["--no-inline-toc", "--share-not-sync"]
    r = subprocess.run(args, capture_output=True, text=True, timeout=900)
    if r.returncode or not dest.exists():
        raise BuildInvalid(f"Calibre could not make the {fmt} file: {(r.stderr or r.stdout)[-300:]}")
    return dest
