"""The text recogniser built into macOS. Fast, runs on this machine, and its language correction can be switched off.

It reads a long s as an f and often an old figure 1 as an I, so it checks modern print only.
"""

from __future__ import annotations

import concurrent.futures as cf
import importlib
import platform
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

from PIL import Image

LANGUAGES = {"en": "en-US", "fr": "fr-FR", "de": "de-DE", "it": "it-IT", "es": "es-ES", "pt": "pt-BR"}
# letters of other alphabets that it returns for Latin ones in old typefaces
LOOKALIKES = str.maketrans("АВЕЅІЈКМНОРСТХУаеѕіјорсухı", "ABESIJKMHOPCTXYaesijopcyxi")
FIGURES = str.maketrans("IilОоOoбЗз", "1110000633")


def ready() -> str | None:
    if platform.system() != "Darwin":
        return "The Mac's text recogniser is only there on a Mac. Kraken is used instead."
    try:
        importlib.import_module("Vision")
    except ImportError:
        return "Not installed. Add it with: uv sync --extra mac"
    return None


def tidy(word: str) -> str:
    """Old figures come back as a mix of figures and letters, such as I2б for 126."""
    if re.search(r"[0-9бЗз]", word):
        figures = word.translate(LOOKALIKES).translate(FIGURES)
        if re.fullmatch(r"\W*\d+\W*", figures):
            return figures
    return word.translate(LOOKALIKES)


def read_page(path: Path, language: str = "en") -> dict:
    # these modules fill themselves in when they load, so a type checker cannot see inside them
    vision, foundation, objc = (cast(Any, importlib.import_module(x)) for x in ("Vision", "Foundation", "objc"))

    with Image.open(path) as im:
        w, h = im.size
    lines: list[dict] = []
    with objc.autorelease_pool():
        ask = vision.VNRecognizeTextRequest.alloc().init()
        ask.setRecognitionLevel_(vision.VNRequestTextRecognitionLevelAccurate)
        ask.setUsesLanguageCorrection_(False)  # a checker must report what it sees, not what is likely
        ask.setRecognitionLanguages_([LANGUAGES.get(language[:2], "en-US")])
        page = vision.VNImageRequestHandler.alloc().initWithURL_options_(
            foundation.NSURL.fileURLWithPath_(str(path.resolve())), None
        )
        ok, error = page.performRequests_error_([ask], None)
        if not ok:
            raise RuntimeError(f"The Mac's text recogniser failed on {path.name}: {error}")
        for found in ask.results() or []:
            best = found.topCandidates_(1)[0]
            text, words = best.string(), []
            for m in re.finditer(r"\S+", text):
                # its ranges count UTF-16 units
                start, size = len(text[: m.start()].encode("utf-16-le")) // 2, len(m.group().encode("utf-16-le")) // 2
                place, _ = best.boundingBoxForRange_error_(foundation.NSMakeRange(start, size), None)
                b = (place or found).boundingBox()
                x, y = b.origin.x, 1 - b.origin.y - b.size.height
                box = [round(x * w), round(y * h), round((x + b.size.width) * w), round((y + b.size.height) * h)]
                words.append({"text": tidy(m.group()), "box": box, "conf": round(float(best.confidence()), 3)})
            if words:
                boxes = [x["box"] for x in words]
                lines.append(
                    {
                        "id": f"l{len(lines):03d}",
                        "words": words,
                        "box": [
                            min(b[0] for b in boxes),
                            min(b[1] for b in boxes),
                            max(b[2] for b in boxes),
                            max(b[3] for b in boxes),
                        ],
                    }
                )
    return {"engine": "apple", "model": "", "lines": lines}


def read_pages(
    pages: list[tuple[int, Path]], language: str, save: Callable[[int, dict], None], check: Callable[[], None]
) -> None:
    def one(job: tuple[int, Path]) -> None:
        check()
        save(job[0], read_page(job[1], language))

    with cf.ThreadPoolExecutor(3) as pool:
        for job in [pool.submit(one, p) for p in pages]:
            job.result()
