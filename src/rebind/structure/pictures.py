"""Pictures printed among the text: places with a lot of ink and no words."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .measure import Line

SMALL = 8  # the page is looked at this many times smaller


def find(path: Path, lines: list[Line], step: float) -> list[list[int]]:
    """Boxes of pictures, from the top down. The words are blanked out, and what ink is left is cut apart along its empty
    rows and columns until each piece is one picture. A picture is at least three and a half lines high and wide."""
    words = [ln.box for ln in lines if not ln.guessed]
    if not words:
        return []
    with Image.open(path) as im:
        w, h = im.size
        g = np.asarray(im.convert("L").resize((w // SMALL, h // SMALL), Image.Resampling.BOX), dtype=np.int16)
    depth = np.percentile(g, 80) - g
    dark = depth > 28
    tall = sorted(b[3] - b[1] for b in words)[len(words) // 2]
    for b in words:
        if b[3] - b[1] < 2.5 * tall or b[3] - b[1] > 1.5 * (b[2] - b[0]):  # a box stretched over several rows hides nothing
            dark[max(0, b[1] // SMALL - 1) : b[3] // SMALL + 1, max(0, b[0] // SMALL - 1) : b[2] // SMALL + 1] = False
    edge = int(0.02 * min(dark.shape))  # the shadow at the edge of the scan
    dark[:edge], dark[-edge:], dark[:, :edge], dark[:, -edge:] = False, False, False, False
    near = sum(np.roll(dark, (dy, dx), (0, 1)).astype(np.int8) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    dark &= near >= 4  # specks
    found = []
    for y0, y1, x0, x1 in pieces(dark, (0, dark.shape[0], 0, dark.shape[1]), max(2, round(0.5 * step / SMALL))):
        part = dark[y0:y1, x0:x1]
        inked = part.mean() >= 0.12 and np.percentile(depth[y0:y1, x0:x1][part], 90) > 60  # a shadow is never so deep
        if inked and min(y1 - y0, x1 - x0) * SMALL >= 3.5 * step:
            found.append([max(0, x0 * SMALL - 6), max(0, y0 * SMALL - 6), min(w, x1 * SMALL + 6), min(h, y1 * SMALL + 6)])
    return sorted(found, key=lambda b: (b[1], b[0]))


Box = tuple[int, int, int, int]


def pieces(dark: np.ndarray, box: Box, least: int) -> list[Box]:
    """Cut a part of the page along bands with no ink in them that are wide enough, across and down in turn."""
    y0, y1, x0, x1 = box
    for down in (True, False):
        ink = np.flatnonzero(dark[y0:y1, x0:x1].any(axis=1 if down else 0))
        if not len(ink):
            return []
        cuts = np.flatnonzero(np.diff(ink) > least)
        runs = [(int(a), int(b) + 1) for a, b in zip(ink[[0, *(cuts + 1)]], ink[[*cuts, -1]], strict=True)]
        if len(runs) > 1:
            parts = [(y0 + a, y0 + b, x0, x1) if down else (y0, y1, x0 + a, x0 + b) for a, b in runs]
            return [x for part in parts for x in pieces(dark, part, least)]
        if down:
            y0, y1 = y0 + runs[0][0], y0 + runs[0][1]
        else:
            x0, x1 = x0 + runs[0][0], x0 + runs[0][1]
    return [(y0, y1, x0, x1)]


def in_rows(drawn: list[list[int]]) -> list[list[list[int]]]:
    """Pictures printed side by side, taken together from left to right."""
    out: list[list[list[int]]] = []
    for b in sorted(drawn, key=lambda b: b[1]):
        for row in out:
            if all(
                min(a[3], b[3]) - max(a[1], b[1]) > 0.8 * min(a[3] - a[1], b[3] - b[1])
                and abs(a[3] - b[3]) < 0.15 * (a[3] - a[1])
                for a in row
            ):
                row.append(b)
                break
        else:
            out.append([b])
    return [sorted(r, key=lambda b: b[0]) for r in out]
