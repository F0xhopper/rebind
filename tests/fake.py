"""The test book, and engines that read it perfectly unless told otherwise."""

from __future__ import annotations

import os
import re
import sys
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import rebind
from rebind import build, proof
from rebind.engines import apple, claude, kraken, rapid
from rebind.errors import ProviderCredit
from rebind.structure import look

FONT = Path(rebind.__file__).parent / "cover" / "fonts" / "EBGaramond.ttf"
W, H, LEFT, TOP, STEP, SIZE = 1000, 1500, 120, 190, 52, 36

PARAS = {
    1: [
        "It was a bright morning when the travellers set out from the village, and the dew was still heavy upon the grass beside the road. "
        "They carried bread and cheese for the journey, and a lantern, for nobody could say how long the forest path would take them.",
        "The eldest walked in front with a staff. He had made the crossing in his youth and remembered every turning of the way, or so he "
        "declared to anybody who would listen, and the others were content to follow where he led them through the morning.",
        "Towards noon they came to a bridge of grey stone, where an old woman sat spinning. She looked at the company for a long while "
        "before she spoke, and when she did her voice was clear and young, which astonished them more than anything she said.",
    ],
    2: [
        "The second day began with rain. It fell softly at first and then with a steady purpose, until the track became a stream and the "
        "stream became a torrent, and the travellers took shelter under a great oak that had stood there since before the abbey was built.",
        "While they waited the youngest told a story about a miller who had married the moon. Nobody believed a word of it, but it passed "
        "the time very well, and by the end even the eldest was smiling at the foolishness of the unhappy miller.",
        "When the rain was over they went on again in better spirits, for the air smelled of earth and leaves, and far below them lay the "
        "valley with its river shining in the sun like a ribbon that somebody had dropped and forgotten.",
    ],
}
NOTE = ("*", "See the history of the abbey, which gives another date.")


def layout() -> list[dict]:
    """Pages as lines: {'text', 'x', 'y', 'size', 'label'}. Words broken at line ends, heads, numbers and a note included."""
    font, small = ImageFont.truetype(str(FONT), SIZE), ImageFont.truetype(str(FONT), 27)
    width = W - 2 * LEFT
    pages = [
        {
            "kind": "title",
            "lines": [
                line("THE FOREST ROAD", None, 300, 60),
                line("BY", None, 480, 30),
                line("JANE EXAMPLE", None, 560, 44),
                line("LONDON", None, 1200, 36),
                line("1901", None, 1260, 36),
            ],
        },
        {"kind": "blank", "lines": []},
    ]
    number = 1
    for chapter, paras in PARAS.items():
        rows = [line(f"CHAPTER {'I' * chapter}", None, 0, 44), line(["THE BRIDGE", "THE OAK"][chapter - 1], None, 0, 40)]
        for p in paras:
            words, x, row = p.split(), LEFT + 40, []
            for w in words:
                if font.getlength(" ".join([*row, w])) > width - (x - LEFT):
                    room = width - (x - LEFT) - font.getlength(" ".join([*row, ""]))
                    cut = (
                        next((c for c in range(len(w) - 3, 3, -1) if font.getlength(w[:c] + "-") < room and w.isalpha()), 0)
                        if len(w) > 8
                        else 0
                    )
                    rows.append(line(" ".join([*row, w[:cut] + "-"] if cut else row), x, 0, SIZE, justify=width - (x - LEFT)))
                    row, x = [w[cut:]], LEFT
                else:
                    row.append(w)
            rows.append(line(" ".join(row), x, 0, SIZE))
        first = True
        while rows:
            take = 15 if first else 17
            here, rows = rows[:take], rows[take:]
            y, out = (TOP + 170 if first else TOP), []
            if not first:
                out.append(
                    line(
                        f"{number} THE FOREST ROAD" if number % 2 == 0 else f"THE FOREST ROAD {number}",
                        None,
                        100,
                        28,
                        label="head",
                    )
                )
            for i, r in enumerate(here):
                r["y"] = y
                y += 90 if first and i == 0 else 110 if first and i == 1 else STEP
                out.append(r)
            if chapter == 2 and first:
                target = next(r for r in out if "abbey" in r["text"])
                target["text"] = target["text"].replace("abbey", "abbey" + NOTE[0], 1)
                out.append(line(f"{NOTE[0]} {NOTE[1]}", LEFT, 1330, 27, label="note"))
            if first:
                out.append(line(str(number), None, 1420, 28, label="number"))
            pages.append({"kind": "text", "lines": out})
            first, number = False, number + 1
    del small
    return pages


def line(text: str, x, y: int, size: int, label: str = "", justify: float = 0) -> dict:
    return {"text": text, "x": x, "y": y, "size": size, "label": label, "justify": justify}


def boxes(ln: dict) -> list[tuple[str, list[int]]]:
    f = ImageFont.truetype(str(FONT), ln["size"])
    words = ln["text"].split()
    x = ln["x"] if ln["x"] is not None else (W - f.getlength(ln["text"])) / 2
    gap = f.getlength(" ")
    if ln["justify"] and len(words) > 1:
        gap = (ln["justify"] - sum(f.getlength(w) for w in words)) / (len(words) - 1)
    out = []
    for w in words:
        n = f.getlength(w)
        out.append((w, [round(x), ln["y"], round(x + n), ln["y"] + ln["size"]]))
        x += n + gap
    return out


PAGES = layout()


def draw(folder: Path) -> Path:
    for i, p in enumerate(PAGES):
        im = Image.new("L", (W, H), 250)
        d = ImageDraw.Draw(im)
        for ln in p["lines"]:
            f = ImageFont.truetype(str(FONT), ln["size"])
            for w, b in boxes(ln):
                d.text((b[0], b[1]), w, fill=20, font=f)
        im.save(folder / f"page {i + 1}.png")
    return folder


class Engines:
    """What the fakes did, and what they should get wrong."""

    def __init__(self):
        self.calls: list[str] = []
        self.misread: dict[str, str] = {}  # the checker's mistakes
        self.slips: dict[str, str] = {}  # the reader's mistakes
        self.dropped: set[str] = set()  # lines the reader leaves out
        self.unread: set[int] = set()
        self.credit_after: int | None = None
        self.judge = None
        self.faults: dict[int, list[dict]] = {}  # what the last check reports, while the book has those words
        self.slow = 0.0
        self.lock = threading.Lock()

    def paid(self, ctx, what: str, usd: float) -> None:
        ctx.hold(usd)
        with self.lock:
            out = self.credit_after is not None and len(self.calls) >= self.credit_after
            self.calls.append(what)
        if out:
            ctx.settle_hold(usd, 0, "fake", what)
            raise ProviderCredit("The Anthropic account is out of credit.")
        time.sleep(self.slow)
        ctx.settle_hold(usd, usd, "fake", what)


def number_of(path: Path) -> int:
    return int(path.stem)


def install(patch) -> Engines:
    e = Engines()

    def read_page(ctx, path, n, *, old, careful=False, effort=None):
        e.paid(ctx, f"read {n}", 0.001)
        if n in e.unread:
            return claude.Reply("Half a", "max_tokens", 0.001, "fake")
        rows = []
        for ln in PAGES[n - 1]["lines"]:
            if ln["text"] in e.dropped and not careful:
                continue
            text = ln["text"]
            for a, b in e.slips.items():
                text = re.sub(rf"\b{a}\b", b, text)
            rows.append(text)
        return claude.Reply("\n".join(rows) or "[blank]", "end_turn", 0.001, claude.SONNET if careful else claude.HAIKU)

    def page_kind(ctx, path, n, total):
        e.paid(ctx, f"kind {n}", 0.0005)
        kind = PAGES[n - 1]["kind"]
        d = {"title": "THE FOREST ROAD", "author": "JANE EXAMPLE", "place": "LONDON", "year": "1901"} if kind == "title" else {}
        return {"kind": kind, **dict.fromkeys(claude.KIND_FIELDS, ""), **d}

    def settle(ctx, strip, a, b, n):
        e.paid(ctx, f"settle {n}", 0.002)
        if e.judge:
            return e.judge(a, b)
        truth = " ".join(ln["text"] for ln in PAGES[n - 1]["lines"])
        inside = lambda s: re.sub(r"\[\[|\]\]", "", s).replace("(nothing) ", "").replace("(nothing)", "").strip()  # noqa: E731
        return ("A", "") if inside(a) in truth else ("B", "") if inside(b) in truth else ("?", "")

    def read_strip(ctx, strip, n):
        e.paid(ctx, f"audit {n}", 0.001)
        return ""

    def look_at(ctx, n, lines, model="", effort=""):
        e.paid(ctx, f"look at page {n}", 0.001)
        out = []
        for i, ln in enumerate(lines, 1):
            title = ln.text in ("THE BRIDGE", "THE OAK")
            if title and out and out[-1]["kind"] == "chapter_heading":
                out[-1]["last"] = i
            else:
                head = ln.text.startswith("CHAPTER") or title
                kind = (
                    "chapter_heading"
                    if head
                    else {"verse": "verse", "table": "table", "entry": "list"}.get(ln.label, "paragraph")
                )
                out.append({"first": i, "last": i, "kind": kind, "continues": False})
        return out

    def read_pages(pages, model, save, check):
        for n, _ in pages:
            check()
            time.sleep(e.slow / 4)
            lines = []
            for ln in PAGES[n - 1]["lines"]:
                words = [{"text": e.misread.get(w, w), "box": b, "conf": 0.9} for w, b in boxes(ln)]
                lines.append(
                    {
                        "id": f"l{len(lines):03d}",
                        "words": words,
                        "box": [words[0]["box"][0], ln["y"], words[-1]["box"][2], ln["y"] + ln["size"]],
                    }
                )
            save(n, {"engine": "kraken", "model": model, "lines": lines})

    def proofread(ctx, n, text, model="", effort=""):
        e.paid(ctx, f"proof {n}", 0.001)
        return [dict(f) for f in e.faults.get(n, []) if f["ebook"] in text]

    def no_network():
        raise AssertionError("a test tried to reach the real service")

    patch(proof, "proofread", proofread)
    patch(look, "ask", look_at)
    patch(build, "who_wrote", lambda *_: None)
    patch(claude, "client", no_network)
    for name, fn in (
        ("read_page", read_page),
        ("page_kind", page_kind),
        ("settle", settle),
        ("read_strip", read_strip),
    ):
        patch(claude, name, fn)
    patch(claude, "signed_in", lambda: None)
    patch(kraken, "read_pages", read_pages)
    patch(rapid, "read_pages", lambda pages, save, check: read_pages(pages, "", save, check))
    patch(apple, "ready", lambda: "not in tests")
    return e


if __name__ == "__main__":  # a worker with these engines, for tests that kill one
    eng = install(setattr)
    eng.slow = float(os.environ.get("FAKE_SLOW", "0"))
    from rebind.jobs.worker import serve

    serve(Path(sys.argv[1]))
