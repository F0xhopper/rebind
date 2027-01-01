"""Page images from folders, ZIP and CBZ archives, and single files, made into plain JPEG pages."""

from __future__ import annotations

import io
import re
import warnings
import zipfile
from collections.abc import Callable, Iterator
from pathlib import Path

from PIL import Image, ImageOps

from ..errors import FileProtected, FileUnreadable, TooLarge

FORMATS = ["JPEG", "PNG", "TIFF", "JPEG2000", "WEBP", "BMP"]
SUFFIXES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".jp2", ".j2k", ".webp", ".bmp"}
LONG_SIDE = 3200
MAX_FILES, MAX_ONE, MAX_ALL = 5000, 200 << 20, 8 << 30
Image.MAX_IMAGE_PIXELS = 150_000_000


def natural(name: str) -> list:
    return [(0, int(x), "") if x.isdigit() else (1, 0, x.lower()) for x in re.split(r"(\d+)", name) if x]


def wanted(name: str) -> bool:
    parts = name.replace("\\", "/").split("/")
    return Path(name).suffix.lower() in SUFFIXES and not any(p.startswith(".") or p == "__MACOSX" for p in parts)


def frames(source) -> int:
    """How many pages one image file holds. Only TIFF files hold more than one."""
    try:
        with Image.open(source, formats=FORMATS) as im:
            return getattr(im, "n_frames", 1) if im.format == "TIFF" else 1
    except (Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        return 1  # save_page says what is wrong with it
    finally:
        if hasattr(source, "seek"):
            source.seek(0)


def save_page(source, dest: Path) -> list[tuple[int, int]]:
    """Save every frame of an image as a page JPEG. Returns the size of each; dest is used for the first only."""
    sizes = []
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            with Image.open(source, formats=FORMATS) as im:
                for i in range(getattr(im, "n_frames", 1) if im.format == "TIFF" else 1):
                    im.seek(i)
                    page = ImageOps.exif_transpose(im)
                    if page.mode in ("RGBA", "LA", "P"):
                        rgba = page.convert("RGBA")
                        page = Image.new("RGB", rgba.size, "white")
                        page.paste(rgba, mask=rgba.getchannel("A"))
                    page = page.convert("L" if page.mode in ("1", "L", "I;16") else "RGB")
                    page.thumbnail((LONG_SIDE, LONG_SIDE), Image.Resampling.LANCZOS)
                    target = dest if i == 0 else dest.with_name(f"{dest.stem}-{i:04d}.jpg")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    page.save(target, "JPEG", quality=90)
                    sizes.append(page.size)
        except (Image.DecompressionBombError, Image.DecompressionBombWarning) as e:
            raise TooLarge("An image in the file is far too large to be a page.") from e
        except (OSError, SyntaxError, ValueError) as e:
            raise FileUnreadable(f"An image could not be read: {e}") from e
    return sizes


def open_zip(path: Path) -> zipfile.ZipFile:
    try:
        return zipfile.ZipFile(path)
    except zipfile.BadZipFile as e:
        raise FileUnreadable("The archive is damaged or is not a ZIP file.") from e


def zip_images(path: Path) -> Iterator[tuple[str, Callable[[], io.BytesIO]]]:
    """Name and contents of each page image, in natural order. Sizes are counted while reading: declared ones can lie."""
    with open_zip(path) as z:
        infos = sorted((i for i in z.infolist() if not i.is_dir() and wanted(i.filename)), key=lambda i: natural(i.filename))
        if len(infos) > MAX_FILES:
            raise TooLarge(f"The archive holds more than {MAX_FILES} images.")
        total = 0
        for info in infos:
            if info.flag_bits & 1:
                raise FileProtected("The archive is password protected.")

            def read(info=info) -> io.BytesIO:
                nonlocal total
                buf = io.BytesIO()
                with z.open(info) as f:
                    while chunk := f.read(1 << 20):
                        buf.write(chunk)
                        total += len(chunk)
                        if buf.tell() > MAX_ONE or total > MAX_ALL:
                            raise TooLarge("The archive unpacks to far more than a book of page images should.")
                buf.seek(0)
                return buf

            yield info.filename, read


def folder_images(path: Path) -> Iterator[tuple[str, Callable[[], Path]]]:
    files = sorted(
        (p for p in path.rglob("*") if p.is_file() and wanted(str(p.relative_to(path)))),
        key=lambda p: natural(str(p.relative_to(path))),
    )
    for p in files[: MAX_FILES + 1]:
        yield str(p.relative_to(path)), lambda p=p: p
