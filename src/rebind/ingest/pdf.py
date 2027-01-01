"""Pages from a PDF: pictures of each page, and the text itself where a page was never a scan."""

from __future__ import annotations

import ctypes
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as raw

from ..errors import FileProtected, FileUnreadable
from .images import LONG_SIDE


def open_pdf(path: Path) -> pdfium.PdfDocument:
    with open(path, "rb") as f:
        if b"%PDF-" not in f.read(1024):
            raise FileUnreadable("This is not a PDF file.")
    try:
        doc = pdfium.PdfDocument(path)
    except pdfium.PdfiumError as e:
        if "assword" in str(e):
            raise FileProtected("The PDF needs a password. Rebind does not open protected files.") from e
        raise FileUnreadable("The PDF is damaged and could not be opened.") from e
    if raw.FPDF_GetSecurityHandlerRevision(doc) != -1:
        doc.close()
        raise FileProtected("The PDF is copy-protected. Rebind does not open protected files.")
    return doc


def scan_scale(page: pdfium.PdfPage) -> tuple[float, bool]:
    """How far to enlarge the page so the scan keeps its own resolution, and whether a picture covers the page."""
    w, h = page.get_size()
    best, covers = 0.0, False
    for obj in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE], max_depth=3):
        x0, y0, x1, y1 = obj.get_bounds()
        pw = obj.get_px_size()[0]
        if x1 - x0 > 0 and (x1 - x0) * (y1 - y0) > 0.5 * w * h:
            covers, best = True, max(best, pw / (x1 - x0))
    limit = LONG_SIDE / max(w, h)
    return min(best or 300 / 72, limit), covers


def text_lines(page: pdfium.PdfPage, scale: float) -> list[dict]:
    """Words with boxes, in image pixels, from the page's own text."""
    tp, height = page.get_textpage(), page.get_size()[1]
    lines: list[dict] = []
    word, box = "", None

    def end_word():
        nonlocal word, box
        if word and box:
            b = [round(v) for v in box]
            last = lines[-1] if lines else None
            mid = (b[1] + b[3]) / 2
            if last and last["box"][1] <= mid <= last["box"][3] and b[0] >= last["box"][2] - 2:
                last["words"].append({"text": word, "box": b, "conf": 1.0})
                last["box"] = [last["box"][0], min(last["box"][1], b[1]), b[2], max(last["box"][3], b[3])]
            else:
                lines.append({"id": f"l{len(lines):03d}", "box": b, "words": [{"text": word, "box": b, "conf": 1.0}]})
        word, box = "", None

    for i in range(tp.count_chars()):
        ch = chr(raw.FPDFText_GetUnicode(tp, i))
        if ch.isspace() or ch == "\x00":
            end_word()
            continue
        x0, x1, y0, y1 = (ctypes.c_double() for _ in range(4))
        raw.FPDFText_GetCharBox(tp, i, x0, x1, y0, y1)
        b = [x0.value * scale, (height - y1.value) * scale, x1.value * scale, (height - y0.value) * scale]
        if box and (b[1] > box[3] or b[3] < box[1]):
            end_word()
        ch = "-" if ch in "\x02\xad" else ch
        word, box = word + ch, b if box is None else [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
    end_word()
    return lines
