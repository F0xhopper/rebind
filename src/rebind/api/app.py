"""The API. It writes settings, corrections and jobs; the worker does the work."""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import re
import shutil
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError

from .. import __version__, corrections, library, settings
from ..book import Book
from ..build import export
from ..cover import draw
from ..engines import apple, claude, kraken, local, rapid
from ..errors import RebindError, TooLarge
from ..jobs.db import Once
from ..jobs.queue import Queue, WrongState, state_of
from ..read import NOT_READ, in_scope

STATUS = {
    "source_not_supported": 422,
    "file_protected": 422,
    "file_unreadable": 422,
    "too_large": 413,
    "details_not_confirmed": 409,
    "wrong_state": 409,
    "cap_too_low": 409,
    "engine_not_ready": 503,
    "not_found": 404,
    "not_local": 403,
    "token_needed": 401,
    "confirm_needed": 409,
    "idempotency_mismatch": 422,
    "in_progress": 409,
    "error": 422,
}
LOCAL = {"localhost", "127.0.0.1", "::1"}
MAX_UPLOAD = 2 << 30


class ApiError(RebindError):
    def __init__(self, code: str, message: str, **extra):
        super().__init__(message, **extra)
        self.code = code


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(Strict):
    type: Literal["link", "path"]
    url: str | None = None
    path: str | None = None


class Run(Strict):
    cap_usd: float = Field(gt=0, le=1000, description="The most this book may ever cost, including what has been spent.")
    quality: Literal["standard", "careful", "offline"] = "standard"
    checker: Literal["auto", "local"] = "auto"
    free: bool = Field(
        False, description="Spend nothing more: finish with what has been read, and leave the open doubts in the review."
    )
    accept_details: bool = Field(False, description="Take the title and author from the title page without asking first.")


class NewBook(Strict):
    source: Source
    run: Run | None = Field(
        None,
        description="Go straight on to a finished book, with the title and author from the title page. Leave out to look first.",
    )


class Details(Strict):
    title: str | None = Field(None, max_length=500)
    subtitle: str | None = Field(None, max_length=500)
    author: str | None = Field(None, max_length=300)
    translator: str | None = Field(None, max_length=300)
    editor: str | None = Field(None, max_length=300)
    publisher: str | None = Field(None, max_length=300)
    place: str | None = Field(None, max_length=200)
    year: int | None = Field(None, ge=1400, le=2100)
    language: str | None = Field(None, pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
    confirmed: bool | None = None


class Editorial(Strict):
    print: Literal["auto", "old", "modern"] | None = None
    long_s: Literal["modern", "keep"] | None = None
    pages: str | None = Field(
        None, pattern=r"^[\d,\- ]*$", description='Only these page images, such as "1-40, 52". Empty for all.'
    )
    use_second: str | None = Field(
        None, pattern=r"^[\d, ]*$", description="Pages to take from the checking engine when the reader cannot read them."
    )


class Change(Strict):
    details: Details | None = None
    settings: Editorial | None = None


class Decision(Strict):
    decision: Literal["accept", "text", "label", "join", "split"]
    text: str | None = Field(None, max_length=2000)
    label: str | None = None
    note: str = Field("", max_length=500)


class NewCorrection(Strict):
    page: int | None = None
    box: tuple[int, int, int, int] | None = None
    action: str
    was: str = ""
    now: str = ""
    note: str = ""


class CoverChange(Strict):
    style: Literal["type", "scan"] | None = None
    page: int | None = Field(None, ge=1)
    title_cover: str | None = Field(None, max_length=200)
    colour: Literal["", "cream", "forest", "navy", "oxblood", "stone"] | None = None


def the_book(ident: str, request: Request) -> Book:
    return library.find(ident, request.app.state.work)


Key = Annotated[str | None, Header(alias="Idempotency-Key", max_length=200)]
BookDep = Annotated[Book, Depends(the_book)]


def create_app(work: Path | None = None, token: str | None = None) -> FastAPI:
    work = work or settings.WORK
    token = settings.TOKEN if token is None else token
    q = Queue(work)
    app = FastAPI(title="Rebind", version=__version__, docs_url="/docs", redoc_url=None, openapi_url="/v1/openapi.json")
    app.state.queue, app.state.work = q, work
    exports: dict[str, threading.Lock] = {}

    @app.exception_handler(RebindError)
    async def rebind_error(_r: Request, e: RebindError) -> JSONResponse:
        return problem(e.code, e.message, e.extra)

    @app.exception_handler(RequestValidationError)
    async def bad_request(_r: Request, e: RequestValidationError) -> JSONResponse:
        first = e.errors()[0]
        return problem("invalid_request", f"{'.'.join(str(x) for x in first['loc'][1:])}: {first['msg']}", {}, 422)

    @app.middleware("http")
    async def only_local(request: Request, call_next):
        """A page open in the browser must not be able to drive this. Host stops name tricks, Origin stops plain requests."""
        if token:
            if request.headers.get("authorization", "") != f"Bearer {token}":
                return problem("token_needed", "Send the token as 'Authorization: Bearer …'.", {})
        else:
            origin = request.headers.get("origin")
            if (
                host_of("//" + request.headers.get("host", "")) not in LOCAL
                or (origin and host_of(origin) not in LOCAL)
                or request.headers.get("sec-fetch-site") == "cross-site"
            ):
                return problem("not_local", "Rebind only answers requests from this computer.", {})
        return await call_next(request)

    def once(request: Request, body: Any, idempotency_key: str | None, act) -> JSONResponse:
        """Do something the first time a key is seen and give the same answer every time after."""
        if not idempotency_key:
            status, answer = act()
            return JSONResponse(answer, status)
        key = f"{request.method} {request.url.path} {idempotency_key}"[:300]
        print_ = hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()
        try:
            with q.sessions.begin() as s:
                s.add(Once(key=key, body=print_, created=time.time()))
        except IntegrityError:
            with q.sessions.begin() as s:
                row = s.get(Once, key)
            if row and row.body != print_:
                raise ApiError("idempotency_mismatch", "That Idempotency-Key was used for a different request.") from None
            if not row or row.status is None:
                raise ApiError("in_progress", "The first request with that Idempotency-Key has not finished.") from None
            return JSONResponse(row.answer, row.status)
        try:
            status, answer = act()
        except BaseException:
            with q.sessions.begin() as s:
                s.delete(s.get(Once, key))
            raise
        with q.sessions.begin() as s:
            row = s.get(Once, key)
            if row:
                row.status, row.answer = status, answer
        return JSONResponse(answer, status)

    def idle(book: Book) -> Book:
        job = q.last(book.id)
        if job and job.state in ("queued", "running"):
            raise WrongState("Rebind is working on this book. Wait, or cancel first.", state=state_of(book, job)[0])
        return book

    def can_run(run: Run | None) -> None:
        missing = local.ready() if run and run.quality == "offline" else None
        if missing:
            raise ApiError("engine_not_ready", missing)

    def start(book: Book, run: Run | None) -> dict:
        """Only collect the pages, or do everything."""
        if not run:
            q.add(book.id, "collect")
            return {"id": book.id, "state": "collecting"}
        book.settings.update(cap_usd=run.cap_usd, quality=run.quality, checker=run.checker)
        book.save()
        q.add(book.id, "run", {"cap_usd": run.cap_usd, "free": run.free})
        return {"id": book.id, "state": "running"}

    # books

    @app.post("/v1/books", status_code=202, tags=["books"])
    def add_book(request: Request, new: NewBook, idempotency_key: Key = None):
        """Create a book from a file or folder on this machine, or from a link. Free, unless 'run' asks for the finished book too."""
        ref = new.source.url if new.source.type == "link" else new.source.path
        if not ref:
            raise ApiError(
                "invalid_request",
                f"A source of type '{new.source.type}' needs '{'url' if new.source.type == 'link' else 'path'}'.",
            )
        if new.source.type == "link" and not re.match(r"^https?://", ref):
            raise ApiError("source_not_supported", "A link starts with http:// or https://.")
        if new.source.type == "path" and not Path(ref).expanduser().exists():
            raise ApiError("file_unreadable", "There is nothing at that path.")
        can_run(new.run)

        def act():
            return 202, start(library.create(ref, work), new.run)

        return once(request, new.model_dump(), idempotency_key, act)

    @app.put("/v1/books/upload", status_code=202, tags=["books"])
    async def upload(
        request: Request,
        filename: Annotated[str, Query(max_length=200)],
        cap_usd: Annotated[float | None, Query(gt=0, le=1000)] = None,
        idempotency_key: Key = None,
    ):
        """Create a book from a PDF, ZIP, CBZ or image sent as the body. With cap_usd, go straight on to a finished book."""
        run = Run(cap_usd=cap_usd) if cap_usd else None
        name = re.sub(r"[^\w. -]", "_", Path(filename.replace("\\", "/")).name).strip(". ") or "book"
        if Path(name).suffix.lower() not in {".pdf", ".zip", ".cbz", ".jpg", ".jpeg", ".png", ".tif", ".tiff"}:
            raise ApiError("file_unreadable", "Send a PDF, a ZIP or CBZ of page images, or an image.")
        root = library.upload_folder(name, work)
        dest, size, seen = root / "source" / name, 0, hashlib.sha256()
        try:
            with open(dest, "wb") as f:
                async for chunk in request.stream():
                    size += len(chunk)
                    if size > MAX_UPLOAD:
                        raise TooLarge(f"The file is larger than {MAX_UPLOAD >> 30} GB.")
                    seen.update(chunk)
                    f.write(chunk)
            if not size:
                raise ApiError("file_unreadable", "The file is empty.")
        except BaseException:
            shutil.rmtree(root, ignore_errors=True)
            raise
        made = False

        def act():
            nonlocal made
            book = Book.create(root)
            book.config["source"].update(type="file", ref=str(dest), name=name)
            book.save()
            made = True
            return 202, start(book, run)

        try:
            return await asyncio.to_thread(once, request, [name, seen.hexdigest(), cap_usd], idempotency_key, act)
        finally:
            if not made:
                shutil.rmtree(root, ignore_errors=True)

    @app.get("/v1/books", tags=["books"])
    def list_books():
        """Every book, newest first."""
        out = []
        for b in library.all_books(work):
            state, reason, _ = state_of(b, q.last(b.id))
            out.append({"id": b.id, "state": state, "reason": reason, "title": b.details["title"], "author": b.details["author"]})
        return {"books": out}

    def whole(book: Book) -> dict:
        state, reason, error = state_of(book, q.last(book.id))
        pages = in_scope(book)
        kinds = Counter(
            "blank"
            if p.get("kind") == "blank"
            else "plate"
            if p.get("kind") == "plate"
            else "left_out"
            if p.get("kind") in NOT_READ
            else "text"
            for p in pages
        )
        built = book.read_json("stages", "build.json")
        off = book.settings["quality"] == "offline"
        d = {**book.details, "year": int(book.details["year"]) if str(book.details["year"]).isdigit() else None}
        src = book.config["source"]
        return {
            "id": book.id,
            "state": state,
            "reason": reason,
            "error": error,
            "details": d,
            "settings": book.settings,
            "source": {
                "type": src["type"],
                "url": src["url"] or (src["ref"] if str(src["ref"]).startswith("http") else None),
                "name": src["name"],
                "rights": src["rights"],
            },
            "print": (book.read_json("pages", "print.json") or {}).get("print"),
            "pages": {"total": len(pages), **kinds},
            "stages": library.stages(book),
            "cost": {
                "estimate_usd": library.estimate(book),
                "spent_usd": round(book.spent(), 4),
                "cap_usd": book.settings["cap_usd"] or None,
            },
            "leaves_machine": [] if off else ["anthropic"],
            "open_items": len(open_items(book)) if built else None,
            "files": files(book),
        }

    @app.get("/v1/books/{ident}", tags=["books"])
    def get_book(book: BookDep):
        """The whole state of a book. Asking for this again and again is enough; the events are a convenience."""
        return whole(book)

    @app.patch("/v1/books/{ident}", tags=["books"])
    def change_book(book: BookDep, change: Change):
        """Confirm or change the details, and choose how the text is edited."""
        idle(book)
        if change.details:
            new = {
                k: (str(v) if k == "year" else v)
                for k, v in change.details.model_dump(exclude_unset=True).items()
                if v is not None
            }
            if new.get("confirmed") and not (new.get("title") or book.details["title"]):
                raise ApiError("details_not_confirmed", "The book needs a title before its details can be confirmed.")
            book.details.update(new)
            if set(new) - {"confirmed"} and "you" not in book.details["from"]:
                book.details["from"].append("you")
        if change.settings:
            book.settings.update({k: v for k, v in change.settings.model_dump(exclude_unset=True).items() if v is not None})
        book.save()
        return whole(book)

    @app.delete("/v1/books/{ident}", status_code=204, tags=["books"])
    def delete_book(book: BookDep, confirm: str = ""):
        """Remove a book and everything in its folder."""
        if confirm != book.id:
            raise ApiError("confirm_needed", f"This removes the book and all its readings. Add ?confirm={book.id} to do it.")
        idle(book)
        shutil.rmtree(book.root)
        q.forget(book.id)
        return Response(status_code=204)

    # running

    @app.post("/v1/books/{ident}/run", status_code=202, tags=["running"])
    def run_book(request: Request, book: BookDep, run: Run, idempotency_key: Key = None):
        """Read, check and build, under a cap on what it may cost. Carries on from wherever the book stopped."""

        def act():
            idle(book)
            if not (book.read_json("stages", "collect.json")):
                raise WrongState("The pages have not been collected yet.", state=state_of(book, q.last(book.id))[0])
            if not book.details["confirmed"] and not run.accept_details:
                raise ApiError(
                    "details_not_confirmed",
                    "Confirm the title and author first, or send accept_details to take them from the title page.",
                )
            if run.cap_usd < book.spent():
                raise ApiError("cap_too_low", f"${book.spent():.2f} has been spent on this book already.")
            can_run(run)
            return 202, start(book, run)

        return once(request, run.model_dump(), idempotency_key, act)

    @app.post("/v1/books/{ident}/build", status_code=202, tags=["running"])
    def build_book(request: Request, book: BookDep, idempotency_key: Key = None):
        """Apply the corrections and build again. Never calls a paid service."""

        def act():
            idle(book)
            if not book.path("labels", "printed.json").exists():
                raise WrongState("The book has not been read yet.", state=state_of(book, q.last(book.id))[0])
            q.add(book.id, "build")
            return 202, {"id": book.id, "state": "running"}

        return once(request, None, idempotency_key, act)

    @app.post("/v1/books/{ident}/cancel", status_code=202, tags=["running"])
    def cancel_book(book: BookDep):
        """Stop after the page being read. Everything done is kept."""
        job = q.cancel(book.id)
        return {"id": book.id, "state": "paused" if job.state == "paused" else "running", "cancelling": job.state != "paused"}

    @app.get("/v1/books/{ident}/events", tags=["running"])
    async def events(request: Request, book: BookDep, last_event_id: Annotated[int, Header(alias="Last-Event-ID")] = 0):
        """Server-sent events, numbered. A reader that was cut off sends Last-Event-ID and misses nothing."""

        async def stream():
            seen, quiet = last_event_id, 0.0
            while not await request.is_disconnected():
                new = await asyncio.to_thread(book.events, seen)
                for e in new:
                    seen = e["n"]
                    yield f"id: {e['n']}\nevent: {e['kind']}\ndata: {json.dumps(e, ensure_ascii=False)}\n\n"
                if not new:
                    quiet += 0.5
                    if quiet >= 15:
                        quiet = 0
                        yield ": still here\n\n"
                await asyncio.sleep(0.5)

        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})

    # pages

    def page_number(book: Book, n: int) -> dict:
        p = next((p for p in book.pages if p["n"] == n), None)
        if not p:
            raise ApiError("not_found", f"This book has no page image {n}.")
        return p

    @app.get("/v1/books/{ident}/pages/{n}", tags=["pages"])
    def get_page(book: BookDep, n: int):
        """Every line of a page: its words, its label, its place, and how each word was settled."""
        p = page_number(book, n)
        t = book.read_json("text", f"{n:04d}.json") or {"lines": []}
        labels = {x["id"]: x for x in (book.read_json("labels", f"{n:04d}.json") or {}).get("lines", [])}
        lines = [
            {
                "id": ln["id"],
                "label": labels.get(ln["id"], {}).get("label"),
                "why": labels.get(ln["id"], {}).get("why"),
                "box": ln["box"],
                "words": [
                    {
                        "text": w.get("t") or f"^{w['ref']}",
                        "box": w.get("box"),
                        "italic": w.get("i", False),
                        "status": w.get("s", "single"),
                    }
                    for w in ln["tokens"]
                ],
            }
            for ln in t["lines"]
        ]
        return {
            "page": n,
            "kind": p.get("kind"),
            "printed": (book.read_json("labels", "printed.json") or {}).get(str(n)),
            "width": p["width"],
            "height": p["height"],
            "image": f"/v1/books/{book.id}/pages/{n}/image",
            "lines": lines,
        }

    @app.get("/v1/books/{ident}/pages/{n}/image", tags=["pages"], response_class=Response)
    def get_image(book: BookDep, n: int, box: Annotated[str | None, Query(pattern=r"^\d+,\d+,\d+,\d+$")] = None):
        """A page of the scan, or part of it."""
        page_number(book, n)
        if not box:
            return FileResponse(book.image(n), media_type="image/jpeg")
        x0, y0, x1, y1 = map(int, box.split(","))
        with Image.open(book.image(n)) as im:
            x1, y1 = min(x1, im.width), min(y1, im.height)
            if x0 >= x1 or y0 >= y1:
                raise ApiError("invalid_request", "The box is empty or outside the page.")
            buf = io.BytesIO()
            im.crop((x0, y0, x1, y1)).save(buf, "JPEG", quality=88)
        return Response(buf.getvalue(), media_type="image/jpeg")

    # review

    def open_items(book: Book) -> list[dict]:
        """What is left to look at. Items decided since the last build are gone already."""
        decided = {m.group(1) for c in corrections.load(book) if (m := re.search(r"item:([0-9a-f]{10})", c.note))} | {
            c.was for c in corrections.load(book) if c.action == "accept"
        }
        return [i for i in (book.read_json("out", "report.json") or {}).get("review", []) if i["id"] not in decided]

    @app.get("/v1/books/{ident}/review", tags=["review"])
    def review(book: BookDep, kind: str | None = None):
        """Places Rebind is not sure of, riskiest first."""
        items = open_items(book)
        out = []
        for i in items:
            if kind and i["kind"] != kind:
                continue
            b = i.get("strip") or i.get("box")
            url = f"/v1/books/{book.id}/pages/{i['page']}/image"
            out.append(
                {**i, "image": url + (f"?box={max(0, b[0] - 40)},{max(0, b[1] - 40)},{b[2] + 40},{b[3] + 40}" if b else "")}
            )
        return {"counts": dict(Counter(i["kind"] for i in items)), "items": out}

    @app.post("/v1/books/{ident}/review/{item}", tags=["review"])
    def decide(book: BookDep, item: str, d: Decision):
        """Decide one. It takes effect at the next build."""
        idle(book)
        i = next((x for x in open_items(book) if x["id"] == item), None)
        if not i:
            raise ApiError("not_found", "There is no open item with that id.")
        note = f"item:{item} {d.note}".strip()
        if d.decision == "accept":
            c = corrections.Correction(None, None, "accept", item, "", d.note)
        elif d.decision == "text":
            if d.text is None:
                raise ApiError(
                    "invalid_request", "Send the words that are printed there as 'text'. An empty text removes the words."
                )
            c = corrections.Correction(i["page"], i.get("box"), "text", i.get("now") or "", d.text, note)
        elif d.decision == "label":
            c = corrections.Correction(i["page"], i.get("box"), "label", i.get("now") or "", d.label or "", note)
        else:
            c = corrections.Correction(i["page"], i.get("box"), d.decision, "", "", note)
        corrections.add(book, c)
        return {"id": item, "decision": d.decision, "open_items": len(open_items(book))}

    @app.get("/v1/books/{ident}/structure", tags=["review"])
    def structure(book: BookDep):
        """The outline beside the printed contents, and everything Rebind removed, joined or guessed."""
        r = book.read_json("out", "report.json")
        if not r:
            raise WrongState("The book has not been built yet.", state=state_of(book, q.last(book.id))[0])
        return {k: r[k] for k in ("outline", "printed_contents", "notes", "removed", "joins", "hyphens", "labels")} | {
            "pages_left_out": r["pages"]["left_out"]
        }

    @app.get("/v1/books/{ident}/corrections", tags=["review"])
    def list_corrections(book: BookDep):
        return {"corrections": corrections.as_dicts(book)}

    @app.post("/v1/books/{ident}/corrections", status_code=201, tags=["review"])
    def add_correction(book: BookDep, new: NewCorrection):
        """Correct anything: a word, a label, a paragraph break, a hyphen or a detail of the book."""
        idle(book)
        c = corrections.Correction(new.page, list(new.box) if new.box else None, new.action, new.was, new.now, new.note)
        corrections.add(book, c)
        return corrections.as_dicts(book)[-1]

    @app.delete("/v1/books/{ident}/corrections/{number}", status_code=204, tags=["review"])
    def undo_correction(book: BookDep, number: int):
        idle(book)
        corrections.remove(book, number)
        return Response(status_code=204)

    # cover and files

    @app.get("/v1/books/{ident}/cover", tags=["files"], response_class=Response)
    def get_cover(book: BookDep):
        """The cover as it would be made now."""
        return Response(draw(book), media_type="image/jpeg")

    @app.patch("/v1/books/{ident}/cover", tags=["files"])
    def change_cover(book: BookDep, change: CoverChange):
        idle(book)
        new = {k: v for k, v in change.model_dump(exclude_unset=True).items() if v is not None}
        if new.get("style") == "scan":
            if not new.get("page"):
                raise ApiError("invalid_request", "Say which page of the scan to use, as 'page'.")
            page_number(book, new["page"])
            new["style"] = "page"
        book.config["cover"].update(new)
        book.save()
        return book.config["cover"]

    def files(book: Book) -> list[dict]:
        built = book.read_json("stages", "build.json")
        if not built:
            return []
        out = []
        for name, path in (
            ("epub", book.path("out", built["epub"])),
            ("report", book.path("out", "report.html")),
            ("report.json", book.path("out", "report.json")),
        ):
            if path.exists():
                out.append(
                    {"format": name, "name": path.name, "bytes": path.stat().st_size, "url": f"/v1/books/{book.id}/files/{name}"}
                )
        return out

    @app.get("/v1/books/{ident}/files", tags=["files"])
    def list_files(book: BookDep):
        return {"files": files(book), "on_request": ["kindle", "kobo"] if shutil.which("ebook-convert") else []}

    @app.get("/v1/books/{ident}/files/{fmt}", tags=["files"], response_class=FileResponse)
    def get_file(book: BookDep, fmt: Literal["epub", "kindle", "kobo", "report", "report.json"]):
        """Download. The Kindle and Kobo copies are made the first time they are asked for, which takes a few seconds."""
        built = book.read_json("stages", "build.json")
        if not built:
            raise WrongState("The book has not been built yet.", state=state_of(book, q.last(book.id))[0])
        if fmt in ("kindle", "kobo"):
            idle(book)
            with exports.setdefault(book.id, threading.Lock()):
                ending = {"kindle": ".azw3", "kobo": ".kepub.epub"}[fmt]
                path = book.path("out", built["epub"].removesuffix(".epub") + ending)
                if not path.exists():
                    path = export(book, fmt)
        else:
            path = book.path("out", {"epub": built["epub"], "report": "report.html"}.get(fmt, fmt))
        kinds = {
            "epub": "application/epub+zip",
            "kobo": "application/epub+zip",
            "kindle": "application/vnd.amazon.mobi8-ebook",
            "report": "text/html",
            "report.json": "application/json",
        }
        return FileResponse(path, media_type=kinds[fmt], filename=None if fmt.startswith("report") else path.name)

    # the service

    @app.get("/v1/engines", tags=["service"])
    def engines():
        """What can read a page, whether it is ready, and whether pages leave this machine."""
        return {"engines": engine_list()}

    @app.get("/v1/health", tags=["service"])
    def health():
        seen = work / "worker.alive"
        age = time.time() - seen.stat().st_mtime if seen.exists() else None
        return {
            "api": "ok",
            "database": "ok",
            "worker": "ok" if age is not None and age < 30 else "not running",
            "version": __version__,
        }

    return app


def engine_list() -> list[dict]:
    try:
        claude.client()
        sign_in = claude.signed_in()
    except Exception as e:
        sign_in = str(e)[:200]
    rows = [
        {
            "name": "claude",
            "does": "reads pages and settles differences",
            "models": [claude.HAIKU, claude.SONNET],
            "problem": sign_in,
            "leaves_machine": True,
            "usd_per_page": [0.002, 0.008],
        },
        {
            "name": "apple",
            "does": "checks modern print on a Mac, several pages a second",
            "models": [],
            "problem": apple.ready(),
            "leaves_machine": False,
            "usd_per_page": [0, 0],
        },
        {
            "name": "rapidocr",
            "does": "checks modern print, two seconds a page: worn pages on a Mac, every page elsewhere",
            "models": ["PP-OCRv6 small"],
            "problem": rapid.ready(),
            "leaves_machine": False,
            "usd_per_page": [0, 0],
        },
        {
            "name": "kraken",
            "does": "checks old print",
            "models": [kraken.OLD],
            "problem": kraken.ready(kraken.OLD),
            "leaves_machine": False,
            "usd_per_page": [0, 0],
        },
        {
            "name": "local",
            "does": "reads clean modern pages offline",
            "models": ["LightOnOCR"],
            "problem": local.ready(),
            "leaves_machine": False,
            "usd_per_page": [0, 0],
        },
    ]
    return [{**r, "ready": r["problem"] is None} for r in rows]


def host_of(url: str) -> str:
    from urllib.parse import urlsplit

    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def problem(code: str, message: str, extra: dict, status: int | None = None) -> JSONResponse:
    status = status or STATUS.get(code, 422)
    return JSONResponse(
        {
            "type": "about:blank",
            "status": status,
            "code": code,
            "title": message.split(". ")[0].rstrip("."),
            "detail": message,
            **extra,
        },
        status,
        media_type="application/problem+json",
    )
