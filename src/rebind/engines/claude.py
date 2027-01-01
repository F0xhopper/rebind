"""Claude: reads pages, settles differences from a picture of the line, says what kind a page is, labels lines.

It is never given another reading of the page it is reading, and never asked to tidy or retype text.
"""

from __future__ import annotations

import base64
import io
import json
import threading
from pathlib import Path
from typing import Any

import anthropic
from PIL import Image

from ..context import Context, Limiter
from ..errors import EngineNotReady

HAIKU, SONNET, OPUS = "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"
# dollars per million tokens, in and out. Changing a model here means scoring it first (rebind eval).
PRICES = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0), OPUS: (4.0, 20.0)}
LONG_SIDE = 2576

READ = (
    "Transcribe the scanned book page exactly as printed, using only your own reading of the image. Transcribe every printed "
    "character on the page from top to bottom. Keep the printed line breaks: one printed line per output line. Keep end-of-line "
    "hyphens as printed. Do not rejoin words. Do not correct, modernise or complete anything. Spell every word, numeral and "
    "abbreviation exactly as printed, even if it looks odd or old-fashioned. If a character is unreadable, write [?]. Do not guess "
    "from memory of any text you may recognise: write only what is on the page. {long_s}Write superscript footnote numbers as a "
    "caret and the number, and footnote signs such as * or † as printed. Put an underscore before and after each run of words printed "
    "in italic type, _like this_, on each line separately. A page printed in two columns: transcribe the whole left column first, then "
    "the right. Notes printed in the outer margins go last, under a line reading [margin]. Ignore handwriting, stains, show-through "
    "and library stamps. Reply with the transcription only, as plain text."
)
LONG_S = "Where the page prints a long s, write ſ, not s and not f. "

SETTLE = (
    "This is a strip cut from a scanned book page: one to three printed lines. Two transcriptions of it differ at the place marked with "
    "double square brackets; (nothing) means that transcription has no word there.\n\nA: {a}\nB: {b}\n\nLook at the printed strip and "
    "decide what is printed at the marked place. Judge by the shapes of the letters, not by which word is more usual or more correct: old "
    "books contain misprints, old spellings and unusual names, and these must be kept as printed. Ignore differences outside the brackets, "
    "differences of capital letters and punctuation, and whether a long s is written ſ or s. A long s is the letter s: do not read it as f."
    "\n\nReply with one line only: A if transcription A matches the print at the marked place, B if transcription B does, or N followed by "
    "the printed word or words if neither does, with no remarks. If the marked place is not in the strip or cannot be read, reply ? alone."
)

STRIP = (
    "This is a strip cut from a scanned book page. Transcribe the printed line in the middle of the strip exactly as printed. Keep "
    "misprints and old spellings. Write a long s as ſ. Reply with the text of that line only."
)

PAGE_KINDS = [
    "cover",
    "blank",
    "library_mark",
    "half_title",
    "title",
    "imprint",
    "dedication",
    "epigraph",
    "contents",
    "illustrations_list",
    "text",
    "index",
    "advertisement",
    "plate",
]
KIND = (
    "This is page image {n} of {total} from a scanned book. Say what kind of page it is.\n"
    "cover: binding, endpaper or spine. blank: no printed text or picture (ignore stains, pencil notes and show-through). library_mark: "
    "only library or scanner matter, such as a bookplate, stamp, date slip, barcode or colour chart. half_title: only the book's short "
    "title. title: the full title page. imprint: printer, copyright or edition statement. dedication, epigraph, contents, "
    "illustrations_list, index: as named. text: any page of the book's own running text, including a preface. advertisement: the "
    "publisher's list of other books. plate: a full-page picture, map or diagram.\n"
    "Fill in the book details only if this is the title page, exactly as printed there but in ordinary capitals; the author's name "
    "without titles, honours or 'by'; leave a field empty if the page does not give it. caption: the printed caption of a plate."
)
KIND_FIELDS = ["title", "subtitle", "author", "translator", "editor", "publisher", "place", "year", "caption"]


def schema(properties: dict[str, Any]) -> dict:
    return {
        "type": "json_schema",
        "schema": {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False},
    }


def encode(image: Image.Image) -> dict:
    buf = io.BytesIO()
    image.save(buf, "JPEG", quality=92)
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()},
    }


def page_image(path: Path) -> dict:
    with Image.open(path) as im:
        im.load()
        if max(im.size) > LONG_SIDE:
            im.thumbnail((LONG_SIDE, LONG_SIDE), Image.Resampling.LANCZOS)
        return encode(im)


def classify(e: Exception) -> tuple[str, float | None]:
    """An account with no credit must not look like a busy server: one never heals by waiting, the other does."""
    if isinstance(e, anthropic.APIStatusError):
        text = str(e).lower()
        if e.status_code == 402 or "credit balance" in text or "billing_error" in text:
            return "credit", None
        if e.status_code in (408, 409, 429, 500, 502, 503, 504, 529):
            wait = e.response.headers.get("retry-after", "")
            return "retry", float(wait) if wait.replace(".", "", 1).isdigit() else None
        return "fail", None
    if isinstance(e, anthropic.APIConnectionError):
        return "retry", None
    return "fail", None


class Reply:
    def __init__(self, text: str, stop: str, usd: float, model: str):
        self.text, self.stop, self.usd, self.model = text, stop, usd, model

    @property
    def whole(self) -> bool:
        """A reply cut off at the limit, or refused, is a failure even when some text came back."""
        return self.stop == "end_turn" and bool(self.text.strip())


_limiter = Limiter("Anthropic", at_once=10)
_client: anthropic.Anthropic | None = None
_client_lock = threading.Lock()


def client() -> anthropic.Anthropic:
    global _client
    with _client_lock:
        if _client is None:
            _client = anthropic.Anthropic(max_retries=0, timeout=600)
        return _client


def signed_in() -> str | None:
    """What is wrong with the sign-in, if anything. Asks for the list of models, which is free."""
    try:
        client().models.list(limit=1)
        return None
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError, TypeError):
        return "There is no working Claude sign-in. Run `ant auth login`, or set ANTHROPIC_API_KEY."
    except anthropic.APIError as e:
        return f"Claude is not answering ({type(e).__name__})."


def ask(
    ctx: Context,
    model: str,
    content: list[Any],
    what: str,
    *,
    max_tokens: int,
    effort: str,
    hold: float,
    fmt: dict | None = None,
) -> Reply:
    config: Any = {"effort": effort}
    if fmt:
        config["format"] = fmt

    def note(text: str) -> None:
        ctx.book.event("note", text=text)

    ctx.hold(hold)
    usd = 0.0
    try:

        def go():
            with client().messages.stream(
                model=model, max_tokens=max_tokens, messages=[{"role": "user", "content": content}], output_config=config
            ) as s:
                return s.get_final_message()

        m = _limiter.call(go, classify, ctx.check_cancelled, note)
        i, o = PRICES[model]
        usd = (m.usage.input_tokens * i + m.usage.output_tokens * o) / 1e6
        return Reply("".join(b.text for b in m.content if b.type == "text"), m.stop_reason or "", usd, m.model)
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
        raise EngineNotReady("Claude refused the sign-in. Run `ant auth login`, or set ANTHROPIC_API_KEY.") from e
    except TypeError as e:  # the SDK's way of saying it found no credentials at all
        if "authentication" in str(e).lower():
            raise EngineNotReady("There is no Claude sign-in. Run `ant auth login`, or set ANTHROPIC_API_KEY.") from e
        raise
    finally:
        ctx.settle_hold(hold, usd, model, what)


def read_page(ctx: Context, path: Path, n: int, *, old: bool, careful: bool = False, effort: str | None = None) -> Reply:
    model = SONNET if careful else HAIKU
    content = [page_image(path), {"type": "text", "text": READ.format(long_s=LONG_S if old else "")}]
    return ask(
        ctx,
        model,
        content,
        f"read page {n}",
        max_tokens=20000,
        effort=effort or ("high" if old and not careful else "medium"),
        hold=0.06 if careful else 0.006,
    )


def settle(ctx: Context, strip: Image.Image, a: str, b: str, n: int) -> tuple[str, str]:
    """'A', 'B', 'N' (with the printed words) or '?'."""
    r = ask(
        ctx,
        SONNET,
        [encode(strip), {"type": "text", "text": SETTLE.format(a=a, b=b)}],
        f"settle page {n}",
        max_tokens=8000,
        effort="medium",  # the same answer as "high" on 59 of 60 places tried, for less
        hold=0.01,
    )
    line = r.text.strip().splitlines()[0].strip() if r.whole else ""
    head, _, rest = line.partition(" ")
    head = head.strip("*.:,()[]")
    if head in ("A", "B"):
        return head, ""
    if head == "N" and rest.strip(" :-"):
        return "N", rest.strip(" :-").strip('"“”[]')
    return "?", line


def read_strip(ctx: Context, strip: Image.Image, n: int) -> str:
    r = ask(
        ctx,
        SONNET,
        [encode(strip), {"type": "text", "text": STRIP}],
        f"audit page {n}",
        max_tokens=8000,
        effort="medium",
        hold=0.01,
    )
    return r.text.strip() if r.whole else ""


def page_kind(ctx: Context, path: Path, n: int, total: int) -> dict:
    fmt = schema({"kind": {"type": "string", "enum": PAGE_KINDS}, **{f: {"type": "string"} for f in KIND_FIELDS}})
    for effort in ("low", "medium"):
        r = ask(
            ctx,
            HAIKU,
            [page_image(path), {"type": "text", "text": KIND.format(n=n, total=total)}],
            f"kind of page {n}",
            max_tokens=6000,
            effort=effort,
            hold=0.004,
            fmt=fmt,
        )
        if r.whole:
            try:
                return json.loads(r.text)
            except json.JSONDecodeError:
                continue
    return {"kind": "text", **dict.fromkeys(KIND_FIELDS, "")}


def label(ctx: Context, prompt: str, ids: list[str], labels: list[str]) -> dict[str, str]:
    """A label for each line identifier. Identifiers and labels are all it can return, so it cannot change a word."""
    fmt = schema(
        {
            "lines": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"id": {"type": "string"}, "label": {"type": "string", "enum": [*labels, "unknown"]}},
                    "required": ["id", "label"],
                    "additionalProperties": False,
                },
            }
        }
    )
    r = ask(ctx, SONNET, [{"type": "text", "text": prompt}], "label lines", max_tokens=16000, effort="medium", hold=0.15, fmt=fmt)
    if not r.whole:
        return {}
    try:
        known = set(ids)
        return {x["id"]: x["label"] for x in json.loads(r.text)["lines"] if x["id"] in known}
    except (json.JSONDecodeError, KeyError):
        return {}
