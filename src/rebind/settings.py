"""Settings of this machine, from the environment. Settings of a book live in its own folder."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def _dir(name: str, *choices: Path) -> Path:
    if os.environ.get(name):
        return Path(os.environ[name]).expanduser()
    return next((c for c in choices if c.exists()), choices[-1])


HERE = Path.cwd()
DATA = Path.home() / ".local" / "share" / "rebind"
WORK = _dir("REBIND_WORK", HERE / "work", DATA / "work")
TOOLS = _dir("REBIND_TOOLS", HERE / ".tools", DATA / "tools")
MODELS = _dir("REBIND_MODELS", TOOLS / "kraken")
PORT = int(os.environ.get("REBIND_PORT", "8765"))
TOKEN = os.environ.get("REBIND_TOKEN", "")
BOOK_CAP = float(os.environ.get("REBIND_BOOK_CAP", "5"))


def java() -> str | None:
    for p in sorted(TOOLS.glob("jdk-*/Contents/Home/bin/java")) + sorted(TOOLS.glob("jdk-*/bin/java")):
        return str(p)
    return os.environ.get("JAVA_HOME") and str(Path(os.environ["JAVA_HOME"], "bin", "java")) or shutil.which("java")


def java_works() -> bool:
    """macOS ships a /usr/bin/java that only says Java is missing."""
    exe = java()
    return bool(exe) and subprocess.run([exe, "-version"], capture_output=True).returncode == 0


def epubcheck() -> Path | None:
    return next(iter(sorted(TOOLS.glob("epubcheck-*/epubcheck.jar"), reverse=True)), None)
