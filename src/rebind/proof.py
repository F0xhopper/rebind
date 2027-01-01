"""The last check: each page of the finished book beside its scan, and the mending of what it finds.

Everything before this looks at words or lines. A fault made while the book was put together (a list taken for notes, a lost
heading, half a page left out) is only seen here. The model can report faults and nothing else. A fault is mended only with a
second witness: for the layout, a printed line that starts at the very words it names; for a word or italics, the judge looking
at that strip of the page. The rest goes to a person. A page is checked again after mending, and a mend that did not help is
taken back.
"""

from __future__ import annotations

import collections
import concurrent.futures as cf
import json
import re
from dataclasses import asdict
from typing import Any

from PIL import Image

from . import marks
from .book import Book, digest
from .context import Context
from .corrections import Correction
from .engines import claude
from .errors import CapReached, ProviderCredit, ProviderDown
from .read import is_old, offline
from .structure.label import CARRIED
from .structure.measure import Line
from .text import is_number, letters

VERSION = 2
NOTE = "the last check"
KINDS = {
    "missing_text": "printed words of the page that the ebook does not have. ebook: the three or four words just before the gap, "
    "or empty at the top of the page. print: the missing words only",
    "extra_text": "words in the ebook that are not printed there, or are there twice. ebook: the words that should go. print: empty",
    "wrong_word": "a word, number or name that differs from the print. ebook: the wrong word with a word on each side. print: the "
    "same words as printed",
    "wrong_order": "passages in the wrong order. ebook: the first words of the passage that is out of place. print: the words "
    "that should come before it",
    "split": "the print begins a new paragraph, list entry or line of verse here, and the ebook runs on. ebook: the first four words "
    "of the part that should begin afresh. One report for each such place",
    "join": "the ebook begins a new block here, and in the print the paragraph, entry or line runs on. ebook: the first four words "
    "of the block that should be joined to the one before. print: the words before it",
    "verse": "a whole block that is printed as lines of verse and that the ebook has run together as prose. ebook: its first words",
    "heading_lost": "a printed heading that the ebook has as ordinary text. ebook: the words of the heading only",
    "heading_false": "ordinary text, a list entry or a date that the ebook has in a heading. ebook: those words only",
    "note_false": "text or list entries of the page that the ebook has as a footnote. ebook: the first words of the block",
    "note_lost": "a printed footnote that the ebook has in the text, or a note mark missing or misplaced. ebook: the words there",
    "italics": "words printed in italics that the ebook has plain, or plain words it has in italics. ebook: those words. print: "
    "the same words, in underscores if they are printed in italics",
}
PROMPT = (
    "You are the last proofreader of an ebook made from a scanned book. The picture is one printed page. Below it is what the "
    "ebook has for that page, block by block. Compare them from the first printed line to the last, and report only real faults in "
    "the ebook.\n\n"
    "How the ebook text is written here: each block starts with its number and kind in square brackets. _Underscores_ mark italics. "
    "^{{3}} is a footnote mark, and a [note 3] block is the footnote it leads to. [picture] stands for a picture cut from the page, "
    "and the words inside that picture are not typed out; a [picture of a table] is right as it is. Lines of verse are on lines of their own.\n\n"
    "These are done on purpose and are never faults: running heads, page numbers, catchwords (the word alone at the foot of an old "
    "page that begins the next), signatures and library stamps are left out; words broken at the end of a line are joined; quotation "
    "marks are curly; spaces before punctuation are closed; a long s (ſ, which looks like f) is written s; headings and opening words "
    "printed in capitals or small capitals are in ordinary letters; a number and the title under it are one heading; footnotes that "
    "restart on each page may be numbered through the chapter; the printer's own misprints and old spellings are kept; [?] is a "
    "letter nobody could read; brackets and commas beside italics may be italic too. The page may begin or end in the middle of a "
    "sentence, a word or a note: (from the page before) and (goes on) say so. The words on the other page are not shown, and a word "
    "broken between two pages is given whole on the first of them.\n\n"
    "For each fault give: kind; block, the number of the block it is in, or 0; ebook, words copied exactly from the ebook; print, "
    "words as printed. The kinds, and what to put in ebook and print:\n{kinds}\n\n"
    "Before you report a fault, look at the place in the picture again. If you are not certain, leave it out. Most pages have no "
    "fault, and an empty list is the right answer for them.\n\nThe ebook has:\n\n{text}"
)
ITALIC = (
    "This is a strip cut from a scanned book page. Look at these words in it: {words}\n\nAre they printed in italic type, slanted "
    "unlike the upright type round them? Reply with one word only: ITALIC if all of them are, UPRIGHT if none of them is, or ? if it "
    "is mixed or you cannot tell."
)


def spell(tokens: list[dict]) -> str:
    """Tokens as the proofreader sees them, with italics between underscores."""
    out, italic = "", False
    for t in tokens:
        if "note" in t:
            out += f"^{{{t['note']}}}"
            continue
        if "t" not in t:
            out += "\n" if "br" in t else ""
            continue
        on = bool(t.get("i"))
        if italic and not on:
            out += "_"
        out += " " if t.get("sp", True) and out and not out.endswith("\n") else ""
        out += ("_" if on and not italic else "") + t["t"]
        italic = on
    return (out + ("_" if italic else "")).strip()


def page_texts(result: dict[str, Any]) -> dict[int, str]:
    """What the finished book has for each page image, as numbered blocks."""
    rows: collections.defaultdict[int, list[tuple[str, str]]] = collections.defaultdict(list)
    notes: collections.defaultdict[int, list[tuple[str, str]]] = collections.defaultdict(list)

    def split(kind: str, tokens: list[dict], page: int, into: dict[int, list[tuple[str, str]]]) -> None:
        parts: list[tuple[int, list[dict]]] = []
        for t in tokens:
            if "page" in t and "t" not in t:  # the marker of a printed page
                continue
            page = t.get("p") or page
            if not parts or parts[-1][0] != page:
                parts.append((page, []))
            parts[-1][1].append(t)
        for i, (n, part) in enumerate(parts):
            words = spell(part)
            if words:
                before, after = "(from the page before) " if i else "", " (goes on)" if i < len(parts) - 1 else ""
                into[n].append((kind, before + words + after))

    names = {
        "p": "paragraph",
        "entry": "list entry",
        "margin": "margin note",
        "ending": "closing line",
        "summary": "summary under the title",
    }
    for s in result["sections"]:
        for b in s["blocks"]:
            kind = b["type"]
            if kind == "heading":
                rows[b["page"]].append(
                    (f"heading, level {b['level']}", b["text"] + "".join(f"^{{{t['note']}}}" for t in b["refs"] if "note" in t))
                )
            elif kind == "figure":
                said = b.get("caption") or ""
                said = said if isinstance(said, str) else spell(said)
                if b.get("table") or b.get("turn"):
                    rows[b["page"]].append(("picture of a table", f"(it shows these words: {b.get('alt') or said})"))
                else:
                    rows[b["page"]].append(("picture", f"caption: {said}" if said else ""))
            elif kind == "verse":
                by_page: collections.defaultdict[int, list[str]] = collections.defaultdict(list)
                for v in b["lines"]:
                    n = next((t["p"] for t in v["tokens"] if t.get("p")), b["page"])
                    by_page[n].append(spell(v["tokens"]))
                for n, lines in by_page.items():
                    rows[n].append(("verse", "\n".join(lines)))
            else:
                split(names.get(kind, kind), b.get("tokens", []), b["page"], rows)
        for x in s["notes"]:
            split(f"note {x['number']}", x["tokens"], x["page"], notes)
    out = {}
    for n in sorted({*rows, *notes}):
        out[n] = "\n".join(f"[{i}: {kind}] {text}".rstrip() for i, (kind, text) in enumerate(rows[n] + notes[n], 1))
    return out


def proofread(ctx: Context, n: int, text: str, model: str = claude.HAIKU, effort: str = "medium") -> list[dict] | None:
    fault = {
        "type": "object",
        "properties": {
            "kind": {"type": "string", "enum": list(KINDS)},
            "block": {"type": "integer"},
            "ebook": {"type": "string"},
            "print": {"type": "string"},
        },
        "required": ["kind", "block", "ebook", "print"],
        "additionalProperties": False,
    }
    kinds = "\n".join(f"- {k}: {v}." for k, v in KINDS.items())
    r = claude.ask(
        ctx,
        model,
        [claude.page_image(ctx.book.image(n)), {"type": "text", "text": PROMPT.format(kinds=kinds, text=text or "(nothing)")}],
        f"proofread page {n}",
        max_tokens=16000,
        effort=effort,
        hold=0.01 if model == claude.HAIKU else 0.08,
        fmt=claude.schema({"faults": {"type": "array", "items": fault}}),
    )
    if not r.whole:
        return None
    try:
        return [f for f in json.loads(r.text)["faults"] if real(f, text, is_old(ctx.book))]
    except (json.JSONDecodeError, KeyError):
        return None


def flat(s: str) -> str:
    return letters([re.sub(r"\^\{\d+\}|\[\d+: [^\]]*\]|\((?:from the page before|goes on)\)|[_/]", "", s)]).replace("ſ", "s")


def real(f: dict, text: str, old: bool = True) -> bool:
    """Whether a reported fault can be one: it must quote the ebook truly, and differ from the print it gives."""
    mine, theirs, whole = flat(f["ebook"]), flat(f["print"]), flat(text)
    if mine not in whole or not (mine or f["kind"] == "missing_text"):
        return False
    if f["kind"] in ("wrong_word", "extra_text", "missing_text") and mine == theirs:
        return False
    if f["kind"] in ("wrong_word", "missing_text") and re.search(r"[-¬]$", f["print"].strip()):  # half of a broken word
        return False
    bare = lambda x: re.sub(r"\d+", "", x)  # noqa: E731
    if f["kind"] == "wrong_word" and bare(mine) == bare(theirs) and (mine in theirs or theirs in mine):  # the number of a note
        return False
    if f["kind"] == "wrong_word" and (not theirs or old and mine.replace("s", "f") == theirs.replace("s", "f")):  # a long s
        return False
    kind, _ = block_of(text, f["block"])
    if (f["kind"] == "heading_lost" and kind.startswith("heading")) or (f["kind"] == "verse" and kind == "verse"):
        return False
    if f["kind"] == "split" and flat(block_of(text, f["block"])[1]).startswith(mine):  # it begins a block already
        return False
    return not (f["kind"] == "missing_text" and (not theirs or len(theirs) > 5 and theirs in whole))


def at_an_edge(f: dict, n: int, texts: dict[int, str]) -> bool:
    """A word broken between two pages, or a catchword, reported as missing or as one too many."""
    if f["kind"] not in ("missing_text", "wrong_word", "extra_text") or len(f["print"].split()) > 6:
        return False
    bare = lambda x: flat(x).replace("f", "s")  # a catchword in old type: Noftre, Nostre  # noqa: E731
    around = [n - 2, n - 1, n + 1, n + 2]
    words = {m: re.sub(r"\[\d+: [^\]]*\]|\([a-z ]*page before\)|\(goes on\)", "", texts.get(m, "")).split() for m in around}
    last = {bare(w) for m in around[:2] for w in words[m][-40:]} | {bare(w) for w in texts[n].split()[-4:]}
    first = [bare(" ".join(words[m][:3])) for m in around[2:]]
    mine, theirs = bare(f["ebook"]), bare(f["print"])
    bit = theirs.replace(mine, "") if mine and mine in theirs else theirs or mine
    if not bit:
        return False
    top = bare(texts[n])[: len(mine) + 30]
    here = bare(texts[n])
    if (not mine or mine in top) and any(w.endswith(bit) and w != bit for w in last):
        return True
    return (not mine or here.endswith(mine) or len(bit) < 12) and any(
        w.startswith(bit) or w.startswith(bit[:-1]) and len(bit) > 3 for w in first
    )


# mending


def union(boxes: list[list[int]]) -> list[int]:
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def begins(lines: list[Line], words: str) -> Line | None:
    """The one printed line that starts with these words."""
    want = flat(words)[:24]
    hits = [
        ln
        for ln in lines
        if not ln.guessed
        and len(want) > 3
        and (got := flat(ln.text))
        and (got.startswith(want) or want.startswith(got) and len(got) > 5)
    ]
    return hits[0] if len(hits) == 1 else None


def block_of(text: str, number: int) -> tuple[str, str]:
    m = re.search(rf"^\[{number}: ([^\]]*)\] ?(.*?)(?=^\[\d+: |\Z)", text, re.S | re.M)
    return (m.group(1), m.group(2).strip()) if m else ("", "")


def lines_of(lines: list[Line], words: str) -> list[Line]:
    whole = flat(words)
    return [
        ln
        for ln in lines
        if not ln.guessed and len(got := (re.sub(r"\d+$", "", flat(ln.text)) or flat(ln.text))) > 3 and got in whole
    ]


def real_note(mine: list[Line], live: list[Line]) -> bool:
    """Whether these lines belong to a note the page bears out: one that runs on from the page before, or one that starts with a
    raised mark that the text above has too."""
    above = {t["ref"] for ln in live if ln.label != "footnote" for t in ln.tokens if "ref" in t}
    for ln in mine:
        if ln.why == CARRIED:
            return True
        start = next(
            (x for x in reversed(live[: live.index(ln) + 1]) if x.label == "footnote" and x.tokens and "ref" in x.tokens[0]), None
        )
        if start and start.tokens[0]["ref"] in above:
            return True
    return False


def layout(f: dict, n: int, text: str, lines: list[Line]) -> list[Correction]:
    """The corrections that mend a fault of layout, or none if the printed lines do not bear it out."""
    live = [ln for ln in lines if ln.label not in ("running_head", "page_number", "signature_mark", "catchword")]
    kind, words = block_of(text, f["block"])
    fix = lambda ln, action, now="": Correction(n, ln.box, action, ln.text[:60], now, f"{NOTE}: {f['kind']}")  # noqa: E731
    if f["kind"] == "split":
        ln = begins(live, f["ebook"])
        if (
            ln is None
            or flat(words).startswith(flat(ln.text)[:20])
            or ln.label in ("chapter_heading", "section_heading", "sub_heading")
        ):
            return []
        return [fix(ln, "split")]
    if f["kind"] == "join":
        ln = begins(live, f["ebook"])
        i = live.index(ln) if ln else 0
        if ln is None or i == 0 or live[i - 1].label != ln.label:
            return []
        runs_on = ln.text[:1].islower() or not re.search(r"[.!?:][\"'”’)\]]*$", live[i - 1].text)
        return [fix(ln, "join")] if runs_on else []
    if f["kind"] == "verse":
        mine = [ln for ln in lines_of(live, words) if ln.label in ("body", "quote", "entry")]
        capital = sum(bool(re.match(r"[\W_]*[A-Z]", ln.text)) for ln in mine)
        return [fix(ln, "label", "verse") for ln in mine] if len(mine) > 1 and capital >= 0.7 * len(mine) else []
    if f["kind"] == "heading_lost":
        said = lines_of(live, f["ebook"])
        mine = [ln for ln in said if ln.label in ("body", "quote", "entry", "verse") and ln.short > 0.5]
        if first := begins(mine, f["ebook"]):  # and the lines that follow it, not the same word elsewhere on the page
            at = live.index(first)
            mine = [ln for k, ln in enumerate(live[at : at + 3], at) if ln in mine and all(x in mine for x in live[at:k])]
        if not mine or len(mine) > 3 or sum(len(flat(ln.text)) for ln in mine) < 0.9 * len(flat(f["ebook"])):
            return []
        return [
            fix(ln, "label", "heading_continued" if k else "sub_heading" if is_number(ln.text.strip(" .")) else "section_heading")
            for k, ln in enumerate(mine)
        ]
    if f["kind"] == "heading_false" and kind.startswith("heading"):
        mine = [ln for ln in lines_of(live, f["ebook"]) if "heading" in ln.label]
        if not mine or sum(len(flat(ln.text)) for ln in mine) < 0.9 * len(flat(f["ebook"])):
            return []
        out = [fix(ln, "label", "body") for ln in mine]
        after = live[live.index(mine[-1]) + 1] if live.index(mine[-1]) + 1 < len(live) else None
        if after and after.label == "heading_continued":  # what is left of the heading stands by itself
            out.append(fix(after, "label", "section_heading"))
        return out
    if f["kind"] == "note_false" and kind.startswith("note"):
        mine = [ln for ln in lines_of(live, words) if ln.label == "footnote" and not (ln.tokens and "ref" in ln.tokens[0])]
        if real_note(mine, live):
            f["refuted"] = True
            return []
        return [fix(ln, "label", "body") for ln in mine]
    return []


def where(f: dict, lines: list[Line]) -> tuple[Line, int, int] | None:
    """The line and the run of its tokens that hold the quoted words, if they are in one place only."""
    want = flat(f["ebook"])
    hits = []
    for ln in lines:
        words = [(i, flat(t["t"])) for i, t in enumerate(ln.tokens) if "t" in t]
        for a in range(len(words)):
            got = ""
            for b in range(a, len(words)):
                got += words[b][1]
                if got == want and words[a][1] and words[b][1]:
                    hits.append((ln, words[a][0], words[b][0]))
                if len(got) >= len(want):
                    break
    return hits[0] if len(hits) == 1 and want else None


def strip_of(ctx: Context, n: int, ln: Line) -> Image.Image:
    with Image.open(ctx.book.image(n)) as im:
        tall = ln.box[3] - ln.box[1]
        return im.convert("RGB").crop(
            (
                max(0, ln.box[0] - tall),
                max(0, ln.box[1] - tall // 2),
                min(im.width, ln.box[2] + tall),
                min(im.height, ln.box[3] + tall // 2),
            )
        )


def wording(ctx: Context, f: dict, n: int, lines: list[Line]) -> list[Correction]:
    """A word, or its italics, put right when the judge sees the same thing in the print."""
    place = where(f, lines)
    if not place or len(f["print"].split()) > 8:
        return []
    ln, a, b = place
    here = [t for t in ln.tokens[a : b + 1] if "t" in t]
    if any(not t.get("box") for t in here) or any(t.get("s") == "human" for t in here):
        return []
    words = lambda ts: " ".join(t["t"] for t in ts if "t" in t)  # noqa: E731
    before, after = words(ln.tokens[max(0, a - 4) : a]), words(ln.tokens[b + 1 : b + 5])
    strip = strip_of(ctx, n, ln)
    if f["kind"] == "italics":
        want = bool(re.search(r"_\S", f["print"]))
        if all(bool(t.get("i")) == want for t in here):
            return []
        r = claude.ask(
            ctx,
            claude.SONNET,
            [claude.encode(strip), {"type": "text", "text": ITALIC.format(words=words(here))}],
            f"italics page {n}",
            max_tokens=4000,
            effort="low",
            hold=0.01,
        )
        said = r.text.strip().strip(".").upper()
        f["refuted"] = said == ("UPRIGHT" if want else "ITALIC")
        if said != ("ITALIC" if want else "UPRIGHT"):
            return []
        return [
            Correction(n, union([t["box"] for t in here]), "italic", words(here), "yes" if want else "no", f"{NOTE}: italics")
        ]
    mine, theirs = [t["t"] for t in here], f["print"].replace("_", "").split()
    if f["kind"] == "missing_text":
        theirs = mine + theirs
    if f["kind"] == "extra_text":
        theirs = []
    while len(mine) > 1 and len(theirs) > 1 and letters([mine[0]]) == letters([theirs[0]]):  # only the words that differ
        before, mine, theirs, here = f"{before} {mine[0]}", mine[1:], theirs[1:], here[1:]
    while len(mine) > 1 and len(theirs) > 1 and letters([mine[-1]]) == letters([theirs[-1]]):
        after, mine, theirs, here = f"{mine[-1]} {after}", mine[:-1], theirs[:-1], here[:-1]
    show = lambda x: f"{before} [[{' '.join(x) or '(nothing)'}]] {after}".strip()  # noqa: E731
    answer, _ = claude.settle(ctx, strip, show(mine), show(theirs), n)
    f["refuted"] = answer == "A"
    if answer == "B" and is_old(ctx.book) and any("f" in w for w in theirs):  # an f here may be a long s: for a person
        return []
    if answer != "B":
        return []
    if not theirs:
        return [Correction(n, union([t["box"] for t in here]), "text", " ".join(mine), "", f"{NOTE}: {f['kind']}")]
    tail = re.search(r"[.,;:!?”’)]*$", mine[-1])  # the punctuation both readings agreed on stays
    if f["kind"] == "wrong_word" and tail and not re.search(r"\W$", theirs[-1]):
        theirs[-1] += tail.group()
    return [Correction(n, union([t["box"] for t in here]), "text", " ".join(mine), " ".join(theirs), f"{NOTE}: {f['kind']}")]


# the stage


def saved(book: Book) -> dict[int, dict]:
    return {int(k): v for k, v in (book.read_json("proof", "pages.json") or {}).items()}


def mends(book: Book) -> list[Correction]:
    return [Correction(**c) for p in saved(book).values() for c in p.get("mends", [])]


def proof(book: Book, ctx: Context) -> bool:
    """Check every page, mend what has two witnesses, and check the mended pages again. Pages that read the same as when they
    were last checked are not paid for again. True if a page taken for a picture turned out to be text, and has to be read."""
    from .structure.assemble import assemble

    if ctx.free or offline(book):
        return False
    pages = saved(book)

    def keep() -> None:
        book.write_json({str(k): v for k, v in sorted(pages.items())}, "proof", "pages.json")

    def look(todo: dict[int, str], texts: dict[int, str]) -> dict[int, list[dict]]:
        out: dict[int, list[dict]] = {}
        with cf.ThreadPoolExecutor(10) as pool:
            jobs = {pool.submit(proofread, ctx, n, t): n for n, t in todo.items()}
            for i, job in enumerate(cf.as_completed(jobs)):
                n, got = jobs[job], job.result()
                if got is not None:
                    no = pages.get(n, {}).get("refuted", [])
                    out[n] = [f for f in got if not at_an_edge(f, n, texts) and [f["kind"], flat(f["ebook"])] not in no]
                ctx.progress("proof", i + 1, len(jobs))
        return out

    a = assemble(book)
    unpaired = {i["page"] for i in a.issues if i["kind"] in ("note_alone", "note_mark")}
    try:
        if unpaired and marks.find(book, ctx, a.pages, unpaired):
            a = assemble(book)
    except (CapReached, ProviderCredit, ProviderDown) as e:
        book.event("note", text=f"The marks of some notes were not looked for. {e}")
    texts = page_texts(a.result)
    first = texts
    fresh = {n: t for n, t in texts.items() if pages.get(n, {}).get("key") not in (key_of(t), key_of(unnumbered(t)))}
    if not fresh:
        return False
    try:
        found = look(fresh, texts)

        def mend(n: int) -> list[Correction]:
            out: list[Correction] = []
            lines, barred = a.pages.get(n, []), pages.get(n, {}).get("barred", [])
            for f in found[n]:
                ctx.check_cancelled()
                words = f["kind"] in ("wrong_word", "extra_text", "missing_text", "italics")
                got = wording(ctx, f, n, lines) if words else layout(f, n, texts[n], lines)
                got = [c for c in got if [c.action, c.was, c.now] not in barred]
                out += [c for c in got if c.target not in {x.target for x in out}]
            return out

        with cf.ThreadPoolExecutor(8) as pool:
            new = dict(zip(found, pool.map(mend, found), strict=True))
    except (CapReached, ProviderCredit, ProviderDown) as e:  # the book is whole without it
        book.event("note", text=f"The last check was not finished, and is not in this book. {e}")
        return False
    before = {n: pages.get(n, {}) for n in found}
    for n in found:
        was = before[n]
        pages[n] = {
            **was,
            "key": key_of(unnumbered(texts[n])),
            "faults": [{k: v for k, v in f.items() if k != "refuted"} for f in found[n] if not f.get("refuted")],
            "refuted": was.get("refuted", []) + [[f["kind"], flat(f["ebook"])] for f in found[n] if f.get("refuted")],
            "mends": was.get("mends", []) + [asdict(c) for c in new[n]],
        }
    kinds = {p["n"]: p for p in book.pages}
    hidden = [
        n
        for n in found
        if kinds[n]["kind"] == "plate" and sum(len(f["print"].split()) for f in found[n] if f["kind"] == "missing_text") >= 8
    ]
    if hidden:  # a page with a picture on it, and text that the book does not have
        all_pages = book.pages
        for p in all_pages:
            if p["n"] in hidden:
                p["kind"] = "text"
                pages.pop(p["n"], None)
        book.save_pages(all_pages)
        book.event(
            "note", text=f"Text was found on {len(hidden)} page{'s' * (len(hidden) > 1)} taken for pictures. Reading them."
        )
    keep()
    changed = [n for n in found if new[n] and n not in hidden]
    if changed:
        texts = page_texts(assemble(book).result)
        try:
            second = look({n: t for n, t in texts.items() if n not in hidden and t != first.get(n)}, texts)
        except (CapReached, ProviderCredit, ProviderDown):
            second = {}
        undone = False
        for n, faults in second.items():
            here = pages.get(n, {"mends": []})
            mine = [asdict(c) for c in new.get(n, [])]
            # worse than it was, or the second look finds fault with the mend itself: taken back, and not tried again
            worse = len(faults) > len(before.get(n, {}).get("faults", [])) + len(found.get(n, []))
            wrong = [m for m in mine if worse or any(objects(f, m) for f in faults)]
            left = [f for f in faults if not any(objects(f, m) for m in wrong)]
            pages[n] = {**here, "key": key_of(texts[n]), "faults": here.get("faults", []) if worse else left}
            if wrong:
                undone = True
                pages[n]["mends"] = [m for m in here["mends"] if m not in wrong]
                pages[n]["barred"] = here.get("barred", []) + [[m["action"], m["was"], m["now"]] for m in wrong]
        keep()
        if undone:
            texts = page_texts(assemble(book).result)
            for n in second:
                if n in texts:
                    pages[n]["key"] = key_of(texts[n])
            keep()
    return bool(hidden)


def objects(f: dict, mend: dict) -> bool:
    """Whether a fault found after mending is about the mend."""
    mine, now = flat(f["ebook"]), flat(mend["now"] if mend["action"] == "text" else mend["was"])
    same = {"text": ("wrong_word", "extra_text", "missing_text"), "italic": ("italics",), "split": ("join",), "join": ("split",)}
    return f["kind"] in same.get(mend["action"], ()) and bool(mine) and bool(now) and (now in mine or mine in now)


def unnumbered(text: str) -> str:
    """The page without the running numbers of its notes: one note more in a chapter does not change the pages after it."""
    return re.sub(r"\^\{\d+\}", "^{}", re.sub(r": note \d+\]", ": note]", text))


def key_of(text: str) -> str:
    return digest("proof", VERSION, claude.HAIKU, text)


ASK = {
    "missing_text": "Words on the page seem to be missing here.",
    "extra_text": "These words may not be on the page.",
    "wrong_word": "This may not be what is printed.",
    "wrong_order": "This passage may be in the wrong place.",
    "split": "A new paragraph, entry or line of verse may begin here.",
    "join": "This may belong to the block before it.",
    "verse": "These lines may be verse.",
    "heading_lost": "This may be a heading.",
    "heading_false": "This may not belong to a heading.",
    "note_false": "This may not be a footnote.",
    "note_lost": "A footnote or its mark may be out of place here.",
    "italics": "The italics may be wrong here.",
}


def open_items(book: Book, pages: dict[int, list[Line]], printed: dict[int, str]) -> list[dict]:
    """What the last check found and could not mend, for a person to look at."""
    out = []
    for n, p in saved(book).items():
        for f in p.get("faults", []):
            lines = [ln for ln in pages.get(n, []) if not ln.guessed]
            place = where(f, lines)
            ln = place[0] if place else begins(lines, f["ebook"])
            words = f["kind"] in ("wrong_word", "extra_text", "italics")
            box = ln.box if ln else None
            if place and words:
                boxes = [t["box"] for t in place[0].tokens[place[1] : place[2] + 1] if t.get("box")]
                box = union(boxes) if boxes else box
            out.append(
                {
                    "id": digest("fault", n, f["kind"], f["ebook"], f["print"])[:10],
                    "kind": "last_check",
                    "fault": f["kind"],
                    "page": n,
                    "printed": printed.get(n, ""),
                    "box": box,
                    "strip": ln.box if ln else None,
                    "question": f"{ASK[f['kind']]} The page seems to have “{f['print'][:120]}”."
                    if f["print"]
                    else ASK[f["kind"]],
                    "now": f["ebook"],
                    "candidates": [f["ebook"], f["print"]] if f["kind"] == "wrong_word" and place else [],
                    "text": "" if f["kind"] == "wrong_word" and place else f"In the book: {f['ebook'] or '(nothing)'}",
                    "before": "",
                    "after": "",
                }
            )
    return out
