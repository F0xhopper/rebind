"""The command line. `rebind make LINK` does everything; the other commands do one part."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from . import __version__, corrections, library, settings
from .book import Book
from .context import Context
from .errors import Paused, RebindError


def say(line: str) -> None:
    end = "\r" if sys.stdout.isatty() else "\n"
    print(f"  {line}".ljust(78), end=end, flush=True)


def context(book: Book, cap: float) -> Context:
    return Context(book, cap, say=say)


def finished(book: Book, r: dict) -> None:
    w = r["words"]
    print(
        f"\n{r['details']['title']}, {r['details']['author'] or 'author unknown'}: {w['total']:,} words, {len(r['outline'])} headings, {r['notes']} footnotes"
    )
    print(
        f"  read the same twice: {100 * w['agreed'] / max(1, w['total']):.2f}%   waiting for you: {len(r['review'])}   cost: ${book.spent():.2f}"
    )
    print(f"  book:   {book.path('out', r['files']['epub'])}\n  report: {book.path('out', 'report.html')}")


def make(a) -> None:
    from .build import run

    book = library.create(a.source, a.work, reuse=True)
    print(f"{book.id}  ({book.root})")
    if a.pages is not None:
        book.settings["pages"] = a.pages
    if a.quality:
        book.settings["quality"] = a.quality
    book.settings["cap_usd"] = a.cap
    for k in ("title", "author", "year", "language"):
        if getattr(a, k):
            book.details.update({k: getattr(a, k)})
            corrections.add(book, corrections.Correction(None, None, "metadata", k, str(getattr(a, k))))
    book.save()
    ctx = context(book, a.cap)
    if a.ask:
        from .ingest import collect

        collect(book, ctx)
        low, high = library.estimate(book)
        answer = input(
            f"\n{book.details['title'] or 'Untitled'}: {len(book.pages)} page images, about ${low:.2f} to ${high:.2f}. Carry on? [y/N] "
        )
        if answer.strip().lower() not in ("y", "yes"):
            return
    finished(book, run(book, ctx))


def status(a) -> None:
    from .jobs.queue import Queue, state_of

    q = Queue(a.work)
    for b in [library.find(a.book, a.work)] if a.book else library.all_books(a.work):
        state, reason, error = state_of(b, q.last(b.id))
        print(f"{b.id:44} {state + (f' ({reason})' if reason else ''):24} ${b.spent():6.2f}  {b.details['title'][:60]}")
        if error:
            print(f"    {error['message']}")


def review(a) -> None:
    book = library.find(a.book, a.work)
    r = book.read_json("out", "report.json") or {"review": []}
    if a.item:
        i = next((x for x in r["review"] if x["id"] == a.item), None)
        if not i:
            raise RebindError("There is no item with that id.")
        if a.accept:
            corrections.add(book, corrections.Correction(None, None, "accept", a.item))
        elif a.text is not None:
            corrections.add(
                book, corrections.Correction(i["page"], i["box"], "text", i.get("now") or "", a.text, f"item:{a.item}")
            )
        elif a.label:
            corrections.add(
                book, corrections.Correction(i["page"], i["box"], "label", i.get("now") or "", a.label, f"item:{a.item}")
            )
        else:
            raise RebindError("Say --accept, --text or --label.")
        print("Noted. Run `rebind build` when you are ready.")
        return
    for i in r["review"]:
        print(f"{i['id']}  page image {i['page']:4}  {i['question']}")
        if i.get("candidates"):
            print(
                f"            …{i['before']} [{i['now']}] {i['after']}…   readings: {' / '.join(c or '(nothing)' for c in i['candidates'])}"
            )
        elif i.get("text"):
            print(f"            {i['text']}")
    print(f"{len(r['review'])} waiting. With pictures: {book.path('out', 'report.html')}")


def rebuild(a) -> None:
    from .build import build

    book = library.find(a.book, a.work)
    finished(book, build(book, context(book, 0)))


def export(a) -> None:
    from .build import export as do

    print(do(library.find(a.book, a.work), a.format))


def evaluate(a) -> None:
    from .eval.score import compare, epub_paragraphs, html_paragraphs

    epub = (
        Path(a.book)
        if a.book.endswith(".epub")
        else library.find(a.book, a.work).path("out", library.find(a.book, a.work).read_json("stages", "build.json")["epub"])
    )
    theirs: list[dict] = []
    for f in a.reference:
        raw = Path(f).read_bytes()
        theirs += (
            html_paragraphs(raw)
            if raw.lstrip()[:1] == b"<"
            else [{"kind": "p", "text": " ".join(p.split())} for p in raw.decode("utf-8").split("\n\n") if p.strip()]
        )
    r = compare([x for x in epub_paragraphs(epub) if x["kind"] == "p"], theirs)
    print(
        json.dumps(r, ensure_ascii=False, indent=1)
        if a.json
        else f"{r['words']:,} words, {r['wrong_words']} different ({100 * r['word_error']:.3f}%), {r['punctuation_differences']} differ in punctuation only\n"
        + "\n".join(f"  {d['before']} [{d['ours']}] theirs: [{d['theirs']}]" for d in r["differences"][:200])
    )


def setup(a) -> None:
    from .setup import install

    install(a.only)


def worker(a) -> None:
    from .jobs.worker import serve

    serve(a.work, a.light)


def serve(a) -> None:
    """The API, with a worker beside it that is started again if it dies."""
    import threading

    import uvicorn

    from .api.app import create_app

    if a.host not in ("127.0.0.1", "localhost", "::1") and not settings.TOKEN:
        raise RebindError("Listening beyond this computer needs a token. Set REBIND_TOKEN.")
    app, stop = create_app(a.work), threading.Event()
    children: dict[str, subprocess.Popen] = {}

    def keep(kind: str) -> None:
        """One worker reads books; a light one downloads and rebuilds, so that neither waits for the other."""
        command = [sys.executable, "-m", "rebind.cli", "--work", str(a.work), "worker", *(["--light"] if kind == "light" else [])]
        while not stop.is_set():
            started = time.monotonic()
            children[kind] = p = subprocess.Popen(command, env={**os.environ, "REBIND_WORKER_CHILD": "1"})
            while p.poll() is None and not stop.wait(0.5):
                pass
            if time.monotonic() - started < 5:
                stop.wait(5)

    for kind in ("main", "light"):
        threading.Thread(target=keep, args=(kind,), daemon=True).start()
    try:
        uvicorn.run(app, host=a.host, port=a.port, log_level="warning" if a.quiet else "info")
    finally:
        stop.set()
        for c in children.values():
            c.terminate()
        for c in children.values():
            try:
                c.wait(20)
            except subprocess.TimeoutExpired:
                c.kill()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rebind", description="Turns a scanned book into an EPUB, and says how far to trust it.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--work", type=Path, default=settings.WORK, help="where books are kept")
    sub = p.add_subparsers(required=True, metavar="command")

    def command(name: str, fn, text: str):
        c = sub.add_parser(name, help=text, description=text)
        c.set_defaults(fn=fn)
        return c

    c = command(
        "make", make, "make a book from a link, a PDF, a ZIP or CBZ, or a folder of page images; run it again to carry on"
    )
    c.add_argument("source")
    c.add_argument(
        "--cap", type=float, default=settings.BOOK_CAP, help="the most this book may cost in dollars (default %(default)s)"
    )
    c.add_argument("--quality", choices=["standard", "careful", "offline"])
    c.add_argument("--pages", help='only these page images, such as "1-40, 52"')
    c.add_argument("--ask", action="store_true", help="show the price and ask before reading")
    for k in ("title", "author", "year", "language"):
        c.add_argument(f"--{k}")
    c = command("status", status, "list the books and their states")
    c.add_argument("book", nargs="?")
    c = command("review", review, "list what is waiting for you, or decide one item")
    c.add_argument("book")
    c.add_argument("item", nargs="?")
    c.add_argument("--accept", action="store_true")
    c.add_argument("--text")
    c.add_argument("--label")
    c = command("build", rebuild, "apply corrections and build again; costs nothing")
    c.add_argument("book")
    c = command("export", export, "make a Kindle or Kobo copy, with Calibre")
    c.add_argument("book")
    c.add_argument("format", choices=["kindle", "kobo"])
    c = command("eval", evaluate, "score a book against a transcription you trust (text or HTML files)")
    c.add_argument("book")
    c.add_argument("reference", nargs="+")
    c.add_argument("--json", action="store_true")
    c = command("serve", serve, "run the API and a worker")
    c.add_argument("--host", default="127.0.0.1")
    c.add_argument("--port", type=int, default=settings.PORT)
    c.add_argument("--quiet", action="store_true")
    c = command("worker", worker, "run a worker only")
    c.add_argument("--light", action="store_true", help="only download and rebuild; leave reading to other workers")
    c = command("setup", setup, "download the checking engine's models and the EPUB checker")
    c.add_argument("--only", choices=["models", "epubcheck", "java"])
    a = p.parse_args(argv)
    a.work = a.work.expanduser().resolve()
    try:
        a.fn(a)
        return 0
    except Paused as e:
        print(f"\nPaused: {e.message}", file=sys.stderr)
        return 3
    except RebindError as e:
        print(f"\n{e.message}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped. Run the same command to carry on.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
