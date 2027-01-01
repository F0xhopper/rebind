"""Pictures printed among the text: places with a lot of ink and no words."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .measure import Line

SMALL = 8  # the page is looked at this many times smaller


def find(path: Path, lines: list[Line], step: float, gutter: float | None) -> list[list[int]]:
    """Boxes of pictures, from the top down. A picture is at least four lines high and a good deal darker than paper."""
    boxes = [ln.box for ln in lines if not ln.guessed]
    if not boxes:
        return []
    with Image.open(path) as im:
        w, h = im.size
        g = np.asarray(im.convert("L").resize((w // SMALL, h // SMALL), Image.Resampling.BOX), dtype=np.int16)
    dark = (np.percentile(g, 80) - g) > 28
    left, right = min(b[0] for b in boxes), max(b[2] for b in boxes)
    sides = [(left, right)] if gutter is None else [(left, right), (left, int(gutter)), (int(gutter), right)]
    found: list[list[int]] = []
    for x0, x1 in sides:
        mine = sorted((b[1], b[3]) for b in boxes if b[2] > x0 + 10 and b[0] < x1 - 10)
        edge = int(0.03 * h)
        for (_, top), (bottom, _) in zip([(0, edge), *mine], [*mine, (h - edge, h)], strict=True):
            top = max([top, *(b for a, b in mine if a < top)])
            if bottom - top < 4 * step:
                continue
            a, b = int(top + 0.3 * step) // SMALL, int(bottom - 0.3 * step) // SMALL
            part = dark[a:b, max(0, x0 // SMALL - 4) : x1 // SMALL + 4]
            rows = np.flatnonzero(part.mean(axis=1) > 0.06)
            if not len(rows):
                continue
            part = part[rows[0] : rows[-1] + 1]
            cols = np.flatnonzero(part.mean(axis=0) > 0.06)
            if len(rows) * SMALL < 3.5 * step or len(cols) * SMALL < 3.5 * step or part.mean() < 0.12:
                continue
            x = max(0, x0 // SMALL - 4)
            box = [
                int(x + cols[0]) * SMALL - 6,
                int(a + rows[0]) * SMALL - 6,
                int(x + cols[-1] + 1) * SMALL + 6,
                int(a + rows[-1] + 1) * SMALL + 6,
            ]
            box = [max(0, box[0]), max(0, box[1]), min(w, box[2]), min(h, box[3])]
            if not any(box[1] < f[3] and f[1] < box[3] and box[0] < f[2] and f[0] < box[2] for f in found):
                found.append(box)
    return sorted(found, key=lambda b: b[1])
