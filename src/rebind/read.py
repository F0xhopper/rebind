"""Stages 2 and 3: say what each page is, tell old print from modern, and read every page twice."""

from __future__ import annotations

import concurrent.futures as cf
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from .book import Book, digest
from .context import Context
from .engines import claude, kraken, local
from .errors import EngineNotReady, PageUnread, RebindError
from .ingest import set_details
from .structure.typography import title_case

FRONT, BACK = 16, 12
NOT_READ = {"cover", "blank", "library_mark", "half_title", "advertisement", "plate"}


def in_scope(book: Book) -> list[dict]:
    """The pages this book is built from: all of them, or the range in its settings ("1-40, 52")."""
    pages, want = book.pages, str(book.settings.get("pages") or "").strip()
    if not want:
        return pages
    keep: set[int] = set()
    for part in want.replace(" ", "").split(","):
        a, _, b = part.partition("-")
        if a.isdigit() and (b.isdigit() or not b):
            keep |= set(range(int(a), int(b or a) + 1))
    return [p for p in pages if p["n"] in keep]


def ink(path: Path) -> float:
    """The share of the page that is darker than the paper around it, edges left out."""
    with Image.open(path) as im:
        im.draft("L", (700, 1000))
        g = im.convert("L")
        g.thumbnail((700, 1000))
        w, h = g.size
        # the paper's own shade: the middle value around each spot, worked out on a small copy because it is slow on a large one
        small = (
            g.resize((w // 8, h // 8), Image.Resampling.BOX).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MedianFilter(5))
        )
        paper = np.asarray(small.resize((w, h), Image.Resampling.BILINEAR), dtype=np.int16)
        d = (paper - np.asarray(g, dtype=np.int16))[int(h * 0.04) : int(h * 0.96), int(w * 0.06) : int(w * 0.94)]
    return float((d > 28).mean())


def offline(book: Book) -> bool:
    return book.settings["quality"] == "offline"


def prepare(book: Book, ctx: Context) -> None:
    """What kind each page is, the book's details from its title page, and whether the print is old."""
    pages, scope = book.pages, in_scope(book)
    if not scope:
        raise RebindError("The page range in the settings holds no pages.")
    key = digest("prepare", 3, [p["n"] for p in scope], book.settings["quality"] == "offline", book.settings["print"])
    if book.done("prepare", key):
        return
    with cf.ThreadPoolExecutor(8) as pool:
        for p, amount in zip(scope, pool.map(lambda p: ink(book.image(p["n"])), scope), strict=True):
            p["ink"] = round(amount, 4)
            p.setdefault("kind", "blank" if amount < 0.0015 else "text")
    ends = [p for p in scope[:FRONT] + scope[FRONT:][-BACK:] if p["ink"] >= 0.0015 and not p.get("digital")]
    usual = sorted(p["ink"] for p in scope)[len(scope) // 2]
    odd = [
        p
        for p in scope
        if p not in ends and 0.0015 <= p["ink"] and not p.get("digital") and not 0.45 * usual < p["ink"] < 1.8 * usual
    ]
    asked = ends + odd
    if not offline(book):
        with cf.ThreadPoolExecutor(8) as pool:
            jobs = {
                pool.submit(claude.page_kind, ctx, book.image(p["n"]), p["n"], len(pages)): p for p in asked if "asked" not in p
            }
            for i, job in enumerate(cf.as_completed(jobs)):
                jobs[job].update(kind=job.result()["kind"], asked=job.result())
                ctx.progress("prepare", i + 1, len(jobs))
    titles = [p for p in scope if p["kind"] == "title"]
    if titles:
        found = {k: v.strip() for k, v in titles[0]["asked"].items() if k not in ("kind", "caption")}
        digits = "".join(c for c in found.get("year", "") if c.isdigit())
        found = {k: title_case(v) if v.isupper() and k != "year" else v for k, v in found.items()}
        found["year"] = digits[:4] if len(digits) >= 4 else ""
        for p in titles[1:]:  # only one page is the title page
            p["kind"] = "text"
        set_details(book, found, "title page")
        book.save()
    in_book = {p["n"]: p for p in scope}
    book.save_pages([in_book.get(p["n"], p) for p in pages])
    decide_print(book, ctx)
    book.mark("prepare", key)


def decide_print(book: Book, ctx: Context) -> None:
    """Old print is print with the long s. Read a few pages from the middle and look for one."""
    want = book.settings["print"]
    if want in ("old", "modern"):
        book.write_json({"print": want, "why": "set by hand"}, "pages", "print.json")
        return
    texts = [p for p in in_scope(book) if p["kind"] == "text" and not p.get("digital")]
    year = str(book.details.get("year") or "")
    seen, sample = 0, []
    if texts and not offline(book):
        middle = sorted(x["ink"] for x in texts)[len(texts) // 2]
        texts.sort(key=lambda p: abs(p["ink"] - middle))
        sample = sorted(texts[:12], key=lambda p: p["n"])[::5][:3]
        with cf.ThreadPoolExecutor(3) as pool:
            for p, r in zip(
                sample, pool.map(lambda p: claude.read_page(ctx, book.image(p["n"]), p["n"], old=True), sample), strict=True
            ):
                seen += r.text.count("ſ")
                if r.whole:
                    book.save_reading("sample", p["n"], {"engine": "claude", "model": r.model, "text": r.text})
    old = seen >= 5 or (offline(book) and year.isdigit() and int(year) < 1800)
    why = f"{seen} long s on {len(sample)} sample pages" if sample else f"printed in {year or 'an unknown year'}"
    book.write_json({"print": "old" if old else "modern", "why": why}, "pages", "print.json")
    book.event("note", text=f"{'Old' if old else 'Modern'} print: {why}.")


def is_old(book: Book) -> bool:
    return (book.read_json("pages", "print.json") or {}).get("print") == "old"


def read(book: Book, ctx: Context) -> None:
    """Both readings of every page, at the same time. A page that cannot be read stops the book; it is never skipped."""
    old, pages = is_old(book), [p for p in in_scope(book) if p["kind"] not in NOT_READ]
    careful = book.settings["quality"] == "careful"
    todo_first = [p for p in pages if stale(book, "first", p, first_key(book, old))]
    todo_second = [p for p in pages if stale(book, "second", p, second_key(book, old, p))]
    total = len(pages)
    done = {"first": total - len(todo_first), "second": total - len(todo_second)}
    errors: list[BaseException] = []
    unread: dict[int, str] = {}
    stop = threading.Event()

    def check() -> None:
        ctx.check_cancelled()
        if stop.is_set():
            raise InterruptedError

    def second() -> None:
        ours = []
        for p in todo_second:
            ready = (
                book.reading("digital", p["n"])
                if p.get("digital")
                else None
                if old or book.settings["checker"] == "local"
                else book.reading("archive", p["n"])
            )
            if ready and (ready["lines"] or p["ink"] < 0.004):
                save_second(p["n"], ready)
            else:
                ours.append((p["n"], book.image(p["n"])))
        if ours:
            kraken.read_pages(ours, kraken.OLD if old else kraken.MODERN, save_second, check)

    by_n = {p["n"]: p for p in pages}

    def save_second(n: int, reading: dict) -> None:
        book.save_reading("second", n, {**reading, "key": second_key(book, old, by_n[n])})
        done["second"] += 1
        ctx.progress("check", done["second"], total)

    def first(p: dict) -> None:
        n = p["n"]
        check()
        if p.get("digital"):
            lines = book.reading("digital", n)["lines"]  # type: ignore[index]
            out = {"engine": "pdf-text", "model": "", "text": "\n".join(" ".join(w["text"] for w in ln["words"]) for ln in lines)}
        elif offline(book):
            out = {"engine": "local", **local.read_page(book.image(n))}
        else:
            r = claude.read_page(ctx, book.image(n), n, old=old, careful=careful)
            if not r.whole:
                r = claude.read_page(ctx, book.image(n), n, old=old, careful=True)
            if not r.whole:
                unread[n] = r.stop
                return
            out = {"engine": "claude", "model": r.model, "text": r.text}
        book.save_reading("first", n, {**out, "key": first_key(book, old)})
        done["first"] += 1
        ctx.progress("read", done["first"], total)

    def guard(fn, *args) -> None:
        try:
            fn(*args)
        except InterruptedError:
            pass
        except BaseException as e:
            errors.append(e)
            stop.set()

    checker = threading.Thread(target=guard, args=(second,))
    checker.start()
    with cf.ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda p: guard(first, p), todo_first))
    checker.join()
    if errors:
        raise next((e for e in errors if not isinstance(e, EngineNotReady)), errors[0])
    allowed = {int(x) for x in str(book.settings.get("use_second", "")).replace(" ", "").split(",") if x.isdigit()}
    for n in sorted(set(unread) & allowed):
        lines = (book.reading("second", n) or {"lines": []})["lines"]
        book.save_reading(
            "first",
            n,
            {
                "engine": "second only",
                "model": "",
                "key": first_key(book, old),
                "text": "\n".join(" ".join(w["text"] for w in ln["words"]) for ln in lines),
            },
        )
        del unread[n]
    if unread:
        raise PageUnread(
            f"These pages could not be read: {', '.join(map(str, sorted(unread)))}. Run the book again, or list them in "
            "use_second in book.toml to use the checking engine's reading for them.",
            pages=sorted(unread),
        )


def first_key(book: Book, old: bool) -> str:
    return digest("first", claude.READ, old, book.settings["quality"], claude.HAIKU, claude.SONNET)


def second_key(book: Book, old: bool, page: dict) -> str:
    return digest("second", old, book.settings["checker"] if not page.get("digital") else "digital")


def stale(book: Book, role: str, page: dict, key: str) -> bool:
    r = book.reading(role, page["n"])
    return not r or r.get("key") != key
