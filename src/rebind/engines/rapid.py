"""PP-OCR through RapidOCR: a small recogniser that runs on any computer's processor, about two seconds a page.

Good on worn and crowded modern print. It does not know the long s.
"""

from __future__ import annotations

import functools
import importlib.util
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..settings import TOOLS
from ..structure.measure import find_gutter

SIDE = 3200  # the longest side it may look at; less and it loses small type


def ready() -> str | None:
    return None if importlib.util.find_spec("rapidocr") else "RapidOCR is not installed. Run: uv sync"


@functools.cache
def engine() -> Any:
    from rapidocr import RapidOCR

    home = TOOLS / "rapidocr"
    home.mkdir(parents=True, exist_ok=True)

    return RapidOCR(
        params={
            "Global.model_root_dir": str(home),
            "Global.return_word_box": True,
            "Global.use_cls": False,
            "Global.max_side_len": SIDE,
            "Global.text_score": 0.3,
            "Global.log_level": "error",
            "Det.limit_side_len": SIDE,
            "Det.limit_type": "max",
            "Rec.rec_batch_num": 16,
        }
    )


def read_page(path: Path) -> dict:
    lines: list[dict] = []
    for found in engine()(str(path)).word_results or []:
        words: list[dict] = []
        for text, conf, corners in found if isinstance(found, (list, tuple)) else []:
            xs, ys = [float(p[0]) for p in corners], [float(p[1]) for p in corners]
            if text.strip():
                box = [round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))]
                words.append({"text": text.strip(), "box": box, "conf": round(float(conf), 3)})
        if words:
            boxes: list[list[int]] = [w["box"] for w in words]
            box = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
            lines.append({"words": words, "box": box})
    lines = by_columns(lines)
    return {"engine": "rapidocr", "model": "PP-OCRv6 small", "lines": [{"id": f"l{i:03d}", **ln} for i, ln in enumerate(lines)]}


def by_columns(lines: list[dict]) -> list[dict]:
    """It returns lines from the top down, straight across. Put the left column before the right one."""
    width = max((ln["box"][2] for ln in lines), default=0)
    gutter = find_gutter({"lines": lines}, width)
    if gutter is None:
        return lines
    out: list[dict] = []
    left: list[dict] = []
    right: list[dict] = []
    for ln in sorted(lines, key=lambda x: x["box"][1]):
        if ln["box"][0] < gutter - 15 and ln["box"][2] > gutter + 15:  # runs across both
            out += [*left, *right, ln]
            left, right = [], []
        else:
            (left if (ln["box"][0] + ln["box"][2]) / 2 < gutter else right).append(ln)
    return [*out, *left, *right]


def read_pages(pages: list[tuple[int, Path]], save: Callable[[int, dict], None], check: Callable[[], None]) -> None:
    for n, path in pages:
        check()
        save(n, read_page(path))
