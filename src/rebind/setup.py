"""`rebind setup`: fetch the programs and model files that are not Python packages. Each is checked before it is used."""

from __future__ import annotations

import hashlib
import platform
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

from . import settings
from .engines import kraken, rapid
from .errors import FileUnreadable
from .ingest.net import Fetcher

MODELS = (
    (
        kraken.OLD,
        "https://zenodo.org/api/records/10592716/files/catmus-print-fondue-large.mlmodel/content",
        "9ed1ed4a6c34e1f4b292b380bf9c5543",
    ),
)
EPUBCHECK = "https://github.com/w3c/epubcheck/releases/download/v5.4.0/epubcheck-5.4.0.zip"


def md5(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "md5").hexdigest()


def install(only: str | None = None) -> None:
    fetch = Fetcher()
    if only in (None, "models"):
        for name, url, want in MODELS:
            dest = settings.MODELS / name
            if dest.exists() and md5(dest) == want:
                print(f"{name}: here already")
                continue
            print(f"{name}: downloading")
            fetch.download(url, dest)
            if md5(dest) != want:
                dest.unlink()
                raise FileUnreadable(f"{name} did not arrive whole. Try again.")
    if only in (None, "epubcheck"):
        if settings.epubcheck():
            print("EPUBCheck: here already")
        else:
            print("EPUBCheck: downloading")
            with tempfile.TemporaryDirectory() as tmp:
                z = fetch.download(EPUBCHECK, Path(tmp, "epubcheck.zip"))
                with zipfile.ZipFile(z) as f:
                    f.extractall(settings.TOOLS)
    if only in (None, "java"):
        if settings.java_works():
            print("Java: here already")
        else:
            system = {"Darwin": "mac", "Linux": "linux"}.get(platform.system())
            chip = {"arm64": "aarch64", "aarch64": "aarch64", "x86_64": "x64"}.get(platform.machine())
            if not system or not chip:
                raise FileUnreadable("Install Java 21 yourself on this system; EPUBCheck needs it.")
            print("Java 21: downloading")
            url = f"https://api.adoptium.net/v3/binary/latest/21/ga/{system}/{chip}/jre/hotspot/normal/eclipse"
            with tempfile.TemporaryDirectory() as tmp:
                t = fetch.download(url, Path(tmp, "jre.tar.gz"))
                with tarfile.open(t) as f:
                    f.extractall(settings.TOOLS, filter="tar")
    if not shutil.which("ebook-convert"):
        print("Calibre is not installed. It is only needed for Kindle and Kobo copies: https://calibre-ebook.com")
    if only in (None, "models"):
        print("RapidOCR: loading its models")
        rapid.engine()  # fetches them the first time and checks them
    if not kraken.program():
        print("Kraken is not installed. It is only needed for books with the long s (before about 1800): uv sync --extra kraken")
