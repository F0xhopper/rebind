"""Stage 6: lines into a book. Paragraphs, hyphens, notes, chapters, and the checks that joining did no harm."""

from __future__ import annotations

import collections
import hashlib
import re
from dataclasses import replace

from rapidfuzz import fuzz

from .. import corrections, marks
from ..book import Book
from ..read import in_scope
from ..text import EDGE, is_name, is_number, key, known, letters
from .label import CARRIED, SIGNATURE, UNCHECKED, jumps, starts_note
from .measure import Line, load
from .passages import BARE, CARRIES_ON, HEADING, REMOVED, TURN
from .pictures import in_rows
from .typography import capital, clean, title_case, typeset

ITEM = re.compile(r"^(?:(?:[„〃]|,,)\s?\S|\d{4}(?:\s*\(about\))?\.?\s?[—–-]|\(?\d{1,3}[.)]\s?[—–-]?\s*[A-Z(“\"])")
POINT = re.compile(r"\((?:\d{1,2}|[a-z]{1,4})\)$")
TERMINAL = re.compile(r"[.!?:][\"'”’)\]]*$")
HEADS = {"chapter_heading": 1, "section_heading": 2, "sub_heading": 3}
APART = {"quote", "verse", "epigraph", "attribution", "ending", "caption", "table", "margin", "entry", "inscription"}
TYPES = (
    ("preface", r"preface"),
    ("foreword", r"foreword"),
    ("introduction", r"introduction|introductory"),
    ("prologue", r"prologue"),
    ("epilogue", r"epilogue"),
    ("appendix", r"appendix|appendices"),
    ("bibliography", r"bibliography"),
    ("glossary", r"glossary"),
    ("afterword", r"afterword"),
    ("dedication", r"dedication"),
    ("index", r"index"),
)


LINKS = {"upon", "under", "on", "in", "le", "de", "la", "by", "the", "super", "next", "cum"}  # Stratford-upon-Avon
PREFIXES = {"con", "com", "dis", "mis", "per", "pro", "sub", "sup", "par", "col", "cor"}  # never a word of their own


PLACE = re.compile(r"^(?:ton|well|moor|ham|born|ley|field|ford|bury|worth|stead|shire|burn|dale|wick|thorpe|borough)s?$")


SPLIT_NAME = re.compile(r"^\W*([A-Z][a-z]+)-([a-z]+)\b")


def place_name(head: str, tail: str) -> bool:
    """'Brad-well' and 'San-born' are one word. 'Virgin-born' is two."""
    return bool(PLACE.search(tail)) and (len(head) <= 4 or tail not in ("born", "worth", "well"))


def captions_of(drawn: list[list[int]], lines: list[Line]) -> dict[str, list[list[int]]]:
    """Which picture or row of pictures each caption line stands under, by its place: across two columns it is not next in
    reading order."""
    out: dict[str, list[list[int]]] = {}
    for ln in sorted((x for x in lines if x.label == "caption" and not x.guessed), key=lambda x: x.box[1]):
        tall = ln.box[3] - ln.box[1]
        best: list[list[int]] = []
        # words the checker did not see carry the whole row's box
        left, right = (f([ln.box[i], *(t["box"][i] for t in ln.tokens if t.get("box"))]) for f, i in ((min, 0), (max, 2)))
        for row in in_rows(drawn):
            over = [b for b in row if b[0] < right and left < b[2] and -tall < ln.box[1] - b[3] < 9 * tall]
            if over and (not best or over[0][3] > best[0][3]):
                best = over
        if best:
            out[ln.id] = best
    return out


def captions_for(drawn: list[list[int]], lines: list[Line]) -> tuple[dict[str, list[list[int]]], dict[tuple, str]]:
    """The caption lines, and the words that belong to each picture. A line across several pictures is shared out between them."""
    told = captions_of(drawn, lines)
    mine: dict[tuple, list[Line]] = {}
    for ln in lines:
        over = told.get(ln.id, [])
        words = [t for t in ln.tokens if "t" in t]
        if len(over) < 2:
            shares = [words] if over else []
        else:
            shares = [[] for _ in over]
            span = over[-1][2] - over[0][0]
            placed = all(t.get("box") and t["box"][2] - t["box"][0] < 0.6 * span for t in words)
            for k, t in enumerate(words):
                if placed:
                    mid = (t["box"][0] + t["box"][2]) / 2
                    at = min(range(len(over)), key=lambda i: abs((over[i][0] + over[i][2]) / 2 - mid))
                elif len(words) % len(over) == 0:  # the checker did not see these words: as many to each
                    at = k * len(over) // len(words)
                else:
                    at = 0
                shares[at].append(t)
            if not all(shares) or any(x[0]["t"][:1].islower() for x in shares[1:]):
                shares = [words]  # one caption for all of them
        for box, share in zip(over, shares, strict=False):
            mine.setdefault(tuple(box), []).append(replace(ln, tokens=share, text=" ".join(t["t"] for t in share)))
    return told, {k: caption_text(v) for k, v in mine.items()}


def scattered(lines: list[Line]) -> bool:
    """A map or a diagram: many scraps of words, and no margin that they begin from."""
    seen = [x for x in lines if not x.guessed]
    if len(lines) < 20 or sorted(len(x.text) for x in lines)[len(lines) // 2] > 12:
        return False
    if len(seen) < 0.5 * len(lines):
        return True
    edges = collections.Counter(x.box[0] // 40 for x in seen)
    return max(edges[k] + edges[k + 1] for k in list(edges)) < 0.3 * len(seen)


def caption_text(lines: list[Line]) -> str:
    """The words under one picture. Captions set side by side under a row of pictures are read one at a time, not across the row."""
    rows = [[t for t in ln.tokens if "t" in t and t.get("box")] for ln in lines]
    flat = " ".join(ln.text for ln in lines)
    if len(lines) < 2 or any(len(r) != sum("t" in t for t in ln.tokens) for r, ln in zip(rows, lines, strict=True)):
        return flat
    tall = max(1, sorted(ln.box[3] - ln.box[1] for ln in lines)[len(lines) // 2])
    spans = sorted((t["box"][0], t["box"][2]) for r in rows for t in r)
    cuts, reach = [], spans[0][1]
    for x0, x1 in spans[1:]:
        if x0 - reach > 2.5 * tall:
            cuts.append((reach + x0) / 2)
        reach = max(reach, x1)
    if not cuts:
        return flat
    parts: list[list[str]] = [[] for _ in range(len(cuts) + 1)]
    for r in rows:
        for t in r:
            parts[sum((t["box"][0] + t["box"][2]) / 2 > c for c in cuts)].append(t["t"])
    if sum(bool(x) for x in parts) < 2 or any(
        sum(any((t["box"][0] + t["box"][2]) / 2 > c for t in r) for r in rows) < 2 for c in cuts
    ):
        return flat  # the gap must run through two rows at least
    return "\n".join(" ".join(x) for x in parts if x)


def free_signs(lines: list[Line]) -> None:
    """A note's sign that the reader ran into the next word, '§Mere's', set free. Only where a note on the page waits for that sign."""
    signs = {x.tokens[0]["ref"] for x in lines if x.label == "footnote" and x.tokens and "ref" in x.tokens[0]} & set("†‡§‖¶")
    signs -= {t["ref"] for x in lines if x.label != "footnote" for t in x.tokens if "ref" in t}
    for ln in lines if signs else []:
        i = next((i for i, t in enumerate(ln.tokens) if t.get("t", "")[:1] in signs and t["t"][1:2].isalpha()), None)
        if ln.label != "footnote" and i is not None:
            sign, t = ln.tokens[i]["t"][0], ln.tokens[i]
            ln.tokens[i : i + 1] = [{"ref": sign}, {**t, "t": t["t"][1:]}]
            signs.discard(sign)


def marked(ln: Line, lines: list[Line]) -> bool:
    """A line of a note that opens with a plain number which stands as a raised mark in the text above."""
    mark = ln.tokens[0].get("t", "") if len(ln.tokens) > 1 else ""
    return mark.isdigit() and any(t.get("ref") == mark for x in lines if x.label != "footnote" for t in x.tokens)


def notes_within(lines: list[Line]) -> None:
    """Short notes may share a line: a raised mark after a finished sentence, with the same mark in the text above."""
    above = {t["ref"] for x in lines if x.label != "footnote" for t in x.tokens if "ref" in t}
    first = {x.tokens[0].get("ref") for x in lines if x.label == "footnote" and x.tokens}
    for ln in [x for x in lines if x.label == "footnote"]:
        for i in range(len(ln.tokens) - 2, 0, -1):
            mark = ln.tokens[i].get("ref")
            if mark in above and mark not in first and TERMINAL.search(ln.tokens[i - 1].get("t", "")):
                rest = ln.tokens[i:]
                new = replace(ln, id=f"{ln.id}n{i}", tokens=rest, text=" ".join(t["t"] for t in rest if "t" in t))
                lines.insert(lines.index(ln) + 1, new)
                ln.tokens = ln.tokens[:i]
                first.add(mark)


JOINED = {"ae": "æ", "oe": "œ", "Ae": "Æ", "Oe": "Œ", "AE": "Æ", "OE": "Œ"}


def ligatures(pages: dict[int, list[Line]]) -> None:
    """A book that prints æ and œ prints them on every page: 'quaeritis' on one is 'quæritis', as on the others."""
    tokens = [t for lines in pages.values() for ln in lines for t in ln.tokens if "t" in t]
    have = collections.Counter(w.lower() for t in tokens for w in re.findall(r"[^\W\d_]*[æœÆŒ][^\W\d_]*", t["t"]))
    whole = sum(have.values()) >= 30  # enough Latin to tell what the printer does
    lone: list[tuple[dict, re.Match]] = []
    for t in tokens:
        for m in reversed(list(re.finditer(r"[^\W\d_]*(?:ae|oe|AE|OE|Ae|Oe)[^\W\d_]*", t["t"]))):
            w = m.group(0)
            latin = re.search(r"ae$|^quae|^prae|^cael|^coel|^saec|^daem|^poen", w, re.I) and not known(w.lower())
            if whole and (have[re.sub("ae", "æ", re.sub("oe", "œ", w.lower()))] or latin):
                lone.append((t, m))
    if len(lone) > 0.5 * sum(have.values()):  # the book has both
        return
    for t, m in lone:
        t["t"] = t["t"][: m.start()] + re.sub("ae|oe|AE|OE|Ae|Oe", lambda x: JOINED[x.group(0)], m.group(0)) + t["t"][m.end() :]


CITED = re.compile(r"^(?:chs?|bk|pt|vol|lib|cap|M|p|pp)[.,]$")


def cited_titles(pages: dict[int, list[Line]]) -> None:
    """A title cited in the notes again and again in italics ('Life, ch. xi.') is in italics where the reader missed them too."""
    slanted: collections.Counter[tuple[str, ...]] = collections.Counter()
    plain: list[tuple[tuple[str, ...], list[dict]]] = []
    for lines in pages.values():
        for ln in lines:
            for a, b in zip(ln.tokens, ln.tokens[1:], strict=False):
                if a.get("t", "").lower() == "i." and b.get("t", "").startswith("e.") and (a.get("i") or b.get("i")):
                    a["i"] = b["i"] = True
            if ln.label != "footnote":
                continue
            words = [t for t in ln.tokens if "t" in t]
            for i, t in enumerate(words):
                if not CITED.match(t["t"]) or not i:
                    continue
                k = i
                while k and i - k < 5 and words[k - 1].get("i"):
                    k -= 1
                if k < i:
                    slanted[tuple(key(x["t"]) for x in words[k:i])] += 1
                else:
                    plain += [
                        (tuple(key(x["t"]) for x in words[k:i]), words[k:i])
                        for k in range(max(0, i - 4), i)
                        if words[k]["t"][:1].isupper()
                    ]
    against = collections.Counter(name for name, _ in plain)
    for name, words in plain:
        if slanted[name] >= 3 and slanted[name] > against[name]:
            for t in words:
                t["i"] = True


def stanza_numbers(lines: list[Line]) -> None:
    """A raised number that opens a line of verse, with no such note on the page, is the number of the stanza."""
    feet = {x.tokens[0].get("ref") for x in lines if x.label == "footnote" and x.tokens}
    for ln in lines:
        if ln.label == "verse" and len(ln.tokens) > 1 and ln.tokens[0].get("t") == "[?]":
            ln.tokens.pop(0)  # a stanza number too small to read: none is better than a wrong one
        if ln.label == "verse" and len(ln.tokens) > 1 and (mark := ln.tokens[0].get("ref", "")).isdigit() and mark not in feet:
            ln.tokens[0] = {"t": mark, "i": False, "stanza": True}


def section_signs(lines: list[Line]) -> None:
    """In 'ch. iv. § 7' the sign is part of the reference and no mark of a note."""
    for ln in lines:
        for i, (t, after) in enumerate(zip(ln.tokens, ln.tokens[1:], strict=False)):
            if i and t.get("ref") == "§" and re.match(r"\d|[ivxlc]+\b", after.get("t", "")):
                ln.tokens[i] = {"t": "§", "i": False}


def stanzas(lines: list[Line]) -> dict[tuple[int, str], bool]:
    """Verse beside its translation, line for line: where the second has as many lines as the first, the first shows where the
    stanzas of both begin. The space between the lines alone is a poor guide."""
    out: dict[tuple[int, str], bool] = {}
    runs: list[list[Line]] = [[]]
    for ln in lines:
        if ln.label in REMOVED:
            continue
        if ln.label != "verse" or runs[-1] and jumps(runs[-1][-1], ln):
            runs.append([])
        if ln.label == "verse" and ln.why != TURN:
            runs[-1].append(ln)
        elif ln.label != "verse":
            runs.append([])
    for a, b in zip(runs, runs[1:], strict=False):
        if len(a) != len(b) or len(a) < 4 or not jumps(a[-1], b[0]) or b[0].indent < a[0].indent + 6:
            continue
        first = [k for k, ln in enumerate(a) if k and (ln.tokens[0].get("stanza") or ln.gap > 1.45)]
        sizes = [y - x for x, y in zip([0, *first], [*first, len(a)], strict=True)]
        if first and len(set(sizes[1:])) == 1 and sizes[0] <= sizes[1]:  # stanzas of one length, the first perhaps begun above
            for run in (a, b):
                out |= {(ln.page, ln.id): k in first for k, ln in enumerate(run) if k}
    return out


def summaries(lines: list[Line]) -> None:
    """The line or two of italics between a chapter's title and its first words, saying what is in it."""
    live = [ln for ln in lines if ln.label not in REMOVED]
    slanted = lambda ln: sum(bool(t.get("i")) for t in ln.tokens if "t" in t) >= 0.8 * max(1, len(ln.text.split()))  # noqa: E731
    for i, head in enumerate(live):
        if head.label != "chapter_heading":
            continue
        j = i + 1
        while j < len(live) and live[j].label in ("heading_continued", "chapter_heading") and not slanted(live[j]):
            j += 1
        k = j
        while k < len(live) and live[k].label not in ("footnote", "verse", "epigraph") and slanted(live[k]):
            k += 1
        title = " ".join(ln.text for ln in live[i:j])
        named = not BARE.fullmatch(title) and not is_number(title.strip(" ."))
        if named and 0 < k - j <= 6 and k < len(live) and live[k].label == "body":
            for ln in live[j:k]:
                ln.label, ln.why = "summary", "italics under the title of a chapter"


class Assembler:
    def __init__(self, book: Book):
        self.book = book
        self.scope = in_scope(book)
        self.title_page = next((p["n"] for p in self.scope if p["kind"] == "title"), 0)
        self.fixes = corrections.load(book)
        decided = [c for c in self.fixes if c.box]  # a person's decision stands over what the last check mended
        self.fixes += [
            m
            for p in (book.read_json("proof", "pages.json") or {}).values()
            for m in (corrections.Correction(**c) for c in p.get("mends", []))
            if not any(c.page == m.page and c.box and m.box and corrections.overlap(c.box, m.box) > 0.5 for c in decided)
        ]
        self.details = dict(book.details)
        self.issues: list[dict] = []
        self.hyphens: list[dict] = []
        self.joins: list[dict] = []
        self.removed: list[dict] = []
        self.sections: list[dict] = []
        self.human: set[str] = set()
        self.result: dict = {}
        self.printed = {int(k): v for k, v in (book.read_json("labels", "printed.json", default={})).items()}
        self.pages: dict[int, list[Line]] = {}
        self.stanzas: dict[tuple[int, str], bool] = {}  # lines of verse known to begin a stanza, or not to
        self.texts: dict[int, dict] = {}
        for p in self.scope:
            t = book.read_json("text", f"{p['n']:04d}.json")
            if t:
                self.texts[p["n"]] = t
                self.pages[p["n"]] = load(t)
        if book.settings["long_s"] and (book.read_json("pages", "print.json") or {}).get("print") == "old":
            for lines in self.pages.values():
                self.printers_mark(lines)
        self.accepted = {c.was for c in self.fixes if c.action == "accept"}
        self.pitch: dict[int, float] = {}  # the usual distance between lines on each page
        for n, lines in self.pages.items():
            rows = [ln for ln in lines if not ln.guessed and len(ln.text) > 15]
            steps = sorted(b.box[3] - a.box[3] for a, b in zip(rows, rows[1:], strict=False) if b.box[3] > a.box[3])
            self.pitch[n] = float(steps[len(steps) // 2]) if steps else 0.0
        self.words_and_labels()
        found = book.read_json("proof", "marks.json", default={}) or {}
        for n, lines in self.pages.items():
            marks.put(lines, found.get(str(n), {}).get("marks", []))
            free_signs(lines)
            notes_within(lines)
            section_signs(lines)
            stanza_numbers(lines)
            self.stanzas |= stanzas(lines)
            summaries(lines)
        # how far this book sets the first line of a paragraph in: the commonest indent, and a line counts from 0.62 of it
        seen = collections.Counter(
            round(ln.indent, 1) for lines in self.pages.values() for ln in lines if ln.label == "body" and 0.4 <= ln.indent <= 3
        )
        usual = max(seen, key=lambda k: seen[k] + seen[round(k + 0.1, 1)] + seen[round(k - 0.1, 1)], default=1.2)
        self.indent = min(0.75, max(0.45, 0.62 * usual))
        ligatures(self.pages)
        cited_titles(self.pages)
        self.vocabulary()
        for n, lines in self.pages.items():  # a line-end hyphen the reader kept inside a word, decided like any other
            for ln in lines:
                for t in ln.tokens:
                    if (m := SPLIT_NAME.match(t.get("t", ""))) and place_name(m.group(1), m.group(2)):
                        t["t"] = t["t"].replace(f"{m.group(1)}-{m.group(2)}", m.group(1) + m.group(2), 1)  # Brad-well
                        t.pop("brk", None)
                    if t.get("brk") and "t" in t and t["t"][t["brk"] - 1 : t["brk"]] == "-":
                        t["t"] = self.hyphen({**t, "t": t["t"][: t["brk"]]}, {"t": t["t"][t["brk"] :]}, n)["t"]

    def printers_mark(self, lines: list[Line]) -> None:
        """A printer's number on the same row as the last words of a note, well away from them."""
        ln = next((x for x in reversed(lines) if not x.guessed and len(x.tokens) > 1), None)
        if ln is None:
            return
        a, b = ln.tokens[-2:]
        if a.get("box") and b.get("box") and "t" in b and SIGNATURE.match(b["t"]) and re.search(r"[.!?]$", a.get("t", "")):
            if b["box"][0] - a["box"][2] > 2.5 * (ln.box[3] - ln.box[1]):
                gone = {"label": "signature_mark", "text": b["t"], "why": "on the row of a note"}
                self.removed.append({"page": ln.page, "box": b["box"], **gone})
                ln.tokens.pop()

    def issue(self, kind: str, page: int, box, question: str, risk: int, **extra) -> None:
        ident = hashlib.sha1(f"{kind}|{page}|{box}|{extra.get('candidates')}".encode()).hexdigest()[:10]
        if ident not in self.accepted:
            self.issues.append(
                {
                    "id": ident,
                    "kind": kind,
                    "page": page,
                    "printed": self.printed.get(page, ""),
                    "box": box,
                    "question": question,
                    "risk": risk,
                    **extra,
                }
            )

    # what a person decided, and the labels

    def words_and_labels(self) -> None:
        for n, lines in self.pages.items():
            page = self.book.read_json("labels", f"{n:04d}.json", default={}) or {}
            saved = {x["id"]: x for x in page.get("lines", [])}
            order = {ident: k for k, ident in enumerate(saved)}  # the labels keep the reading order
            if len(order) == len(lines):
                lines.sort(key=lambda ln: order.get(ln.id, len(order)))
            for ln in lines:
                x = saved.get(ln.id)
                if x:
                    ln.label, ln.why, ln.size, ln.indent, ln.short, ln.gap = (
                        x[k] for k in ("label", "why", "size", "indent", "short", "gap")
                    )
                    ln.starts = x.get("starts")
        for c in self.fixes:
            lines, place, page = self.pages.get(c.page or 0, []), c.box or [0, 0, 0, 0], c.page or 0
            if c.action == "text":
                hit = [
                    (ln, t)
                    for ln in lines
                    for t in ln.tokens
                    if "t" in t and t.get("box") and corrections.overlap(t["box"], place) > 0.5
                ]
                same = [x for x in hit if key(x[1]["t"]) in {key(w) for w in c.was.split()}]
                hit = same or hit
                mended = c.note.startswith("the last check")
                if m := re.search(r"item:([0-9a-f]{10})", c.note):
                    self.human.add(m.group(1))
                if not hit and not c.was and c.now:
                    self.insert(lines, c)
                    continue
                if not hit:
                    self.issue(
                        "correction_lost", page, c.box, f"The correction '{c.was}' to '{c.now}' no longer finds its place.", 3
                    )
                    continue
                for k, (_, t) in enumerate(hit):
                    t.update(t="" if k else c.now, s="settled" if mended else "human")
                if not mended:
                    self.human |= {t["d"] for _, t in hit if "d" in t}
                for ln, _ in hit:
                    ln.tokens = [t for t in ln.tokens if "ref" in t or t["t"]]
            elif c.action == "italic":
                for ln in lines:
                    for t in ln.tokens:
                        if "t" in t and t.get("box") and corrections.overlap(t["box"], place) > 0.5:
                            t["i"] = c.now == "yes"
            elif c.action == "label":
                for ln in lines:
                    if ln.why == CARRIED and c.note.startswith("the last check"):
                        continue  # the end of a long note has no mark of its own, and is still a note
                    if corrections.overlap(ln.box, place) > 0.5:
                        ln.label = "running_head" if c.now == "remove" else c.now
                        ln.why = "the last check" if c.note.startswith("the last check") else "a person"
                seen = False
                for ln in (x for x in lines if x.label not in REMOVED):  # nothing but notes comes after a note
                    if seen and ln.label == "body" and ln.why == "the last check" and ln.size < 0.93:
                        ln.label = "footnote"
                    seen = seen or ln.label == "footnote"
            elif c.action == "metadata" and c.was in self.details:
                self.details[c.was] = c.now

    def insert(self, lines: list[Line], c: corrections.Correction) -> None:
        """Words a person found on the page that are not in the text at all."""
        assert c.box and c.page
        mid = (c.box[1] + c.box[3]) / 2
        new = [{"t": w, "i": False, "box": c.box, "s": "human"} for w in c.now.split()]
        on = next((ln for ln in lines if ln.box[1] <= mid <= ln.box[3] and not ln.guessed), None)
        if on:
            at = next((i for i, t in enumerate(on.tokens) if t.get("box") and t["box"][0] >= c.box[0]), len(on.tokens))
            on.tokens[at:at] = new
        else:
            at = next((i for i, ln in enumerate(lines) if (ln.box[1] + ln.box[3]) / 2 > mid), len(lines))
            lines.insert(at, Line(c.page, f"h{at}", new, c.box, text=c.now))

    def vocabulary(self) -> None:
        """Every word as it is set in the middle of a line, in all its forms. The best evidence for hyphens and capitals."""
        self.vocab: collections.Counter[str] = collections.Counter()
        self.forms: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
        for lines in self.pages.values():
            broken = False
            for ln in lines:
                words = [t["t"] for t in ln.tokens if "t" in t]
                start, broken = int(broken), bool(words) and words[-1].endswith(("-", "¬"))
                for w in words[start : len(words) - broken]:
                    bare = clean(w, "modern").strip(EDGE + "“”‘’—")
                    self.vocab[bare.lower()] += 1
                    if not ln.caps:
                        self.forms[bare.lower()][bare] += 1

    def normal_case(self, w: str) -> str:
        bare = w.strip(EDGE + "“”‘’—")
        forms = self.forms.get(bare.lower())
        best = max((f for f in forms if not f.isupper() or len(f) == 1), key=lambda f: forms[f], default=None) if forms else None
        if best is None and is_name(bare):
            best = capital(bare.lower())
        return w.replace(bare, best or bare.lower()) if bare else w

    # lines into blocks

    def hyphen(self, a: dict, b: dict, page: int) -> dict:
        """A word broken at the end of a line, put back together on the evidence of the whole book."""
        head, tail = a["t"][:-1], b["t"]
        bare = key(tail)
        joined, kept = key(head + tail), f"{key(head)}-{bare}"
        want = next(
            (
                c.now
                for c in self.fixes
                if c.action == "hyphen"
                and c.page == page
                and a.get("box")
                and c.box
                and corrections.overlap(a["box"], c.box) > 0.5
            ),
            None,
        )
        part = key(head).rsplit("-", 1)[-1]  # of 'hole-and-', the 'and'
        together, apart = self.vocab[joined], self.vocab[kept]
        if want:
            keep, why = want == "keep", "a person"
        elif together or apart:
            keep, why = apart > together, "the same word elsewhere in this book"
        elif head[:1].isupper() and bare.split("-")[0] in LINKS and (len(bare) > 3 or "-" in bare) and not known(joined):
            keep, why = True, "the name of a place"
        elif known(joined) and not re.match(r"[A-Z]", tail):
            keep, why = False, "a word list"
        elif re.match(r"[A-Z]", tail):
            keep, why = True, "the second half has a capital"
        elif head[:1].isupper() and not head.isupper() and place_name(key(head), bare):
            keep, why = False, "the ending of a name"
        elif part in PREFIXES:
            keep, why = False, "the first half is never a word of its own"
        elif head[:1].isupper() and not head.isupper() and "-" not in key(head) and not self.vocab[bare]:
            keep, why = False, "a name, and its second half is no word of this book"
        elif "-" in key(head) or (
            known(bare)
            and len(bare) > 2
            and (part in ("re", "co", "ex", "non", "un", "pre", "anti", "semi", "self") or known(part) and len(part) > 2)
        ):
            keep, why = True, "the halves are words and the joined form is not"
        else:
            keep, why = False, "no evidence: joined, as is usual"
        self.hyphens.append(
            {
                "page": page,
                "box": a.get("box"),
                "halves": [a["t"], b["t"]],
                "word": head + ("-" if keep else "") + tail,
                "why": why,
            }
        )
        states = {a.get("s"), b.get("s")}
        state = next((s for s in ("human", "settled", "single", "rule", "marker", "format") if s in states), "agreed")
        return {**a, "t": head + ("-" if keep else "") + tail, "s": state, "i": a.get("i") and b.get("i")}

    def run_on(self, tokens: list[dict], more: list[dict], page: int) -> None:
        """Add a line's tokens to a paragraph. A page mark met in the middle of a broken word goes after the word."""
        more = [dict(t) for t in more]
        last = next((i for i in range(len(tokens) - 1, -1, -1) if "t" in tokens[i]), None)
        first = next((i for i, t in enumerate(more) if "t" in t), None)
        if last is not None and first is not None and re.search(r"\d-$", tokens[last]["t"]) and more[first]["t"][:1].isdigit():
            tokens[last] = {**tokens[last], "t": tokens[last]["t"] + more.pop(first)["t"]}  # 540-604, broken after the dash
            last = None
        if (
            last is not None
            and first is not None
            and re.search(r"[^\W\d_]-$", tokens[last]["t"])
            and re.match(r"-?[“\"'(]?\w", more[first]["t"])
        ):
            more[first]["t"] = more[first]["t"].removeprefix("-")
            tokens[last] = self.hyphen(tokens[last], more.pop(first), tokens[last].get("p", page))
        tokens += more

    def fix(self, action: str, ln: Line, first_on_page: bool) -> bool:
        return any(
            c.action == action
            and c.page == ln.page
            and (corrections.overlap(ln.box, c.box) > 0.5 if c.box else first_on_page)
            and not (ln.label == "verse" and c.note.startswith("the last check"))  # each line of verse stands alone already
            for c in self.fixes
        )

    def build(self) -> dict:
        self.section("frontmatter", "")
        para: dict | None = None
        before: Line | None = None
        notes: dict | None = None
        above: Line | None = None  # the line of a note before this one
        pending_page: str | None = None
        for p in self.scope:
            n, kind = p["n"], p["kind"]
            pending_page = self.printed.get(n) or pending_page if n in self.pages else pending_page
            if self.printed.get(n):
                pending_page = self.printed[n]
            if kind == "plate":
                self.figure(
                    {"type": "figure", "page": n, "box": None, "caption": p.get("asked", {}).get("caption", ""), "alt": ""}
                )
                continue
            lines = self.pages.get(n, [])
            if kind in ("title", "imprint", "contents", "illustrations_list"):
                continue
            if kind == "text" and n < self.title_page and sum(len(ln.text.split()) for ln in lines) < 12:
                continue  # a library's or a scanner's own notice before the title page
            if kind in ("dedication", "epigraph") and any(ln.label in ("body", "inscription") for ln in lines):
                self.section(kind, "")
                para = None
            if kind == "index":
                para = before = None
                self.index(lines, pending_page)
                pending_page = None
                continue
            live = [ln for ln in lines if ln.label not in REMOVED]
            self.removed += [
                {"page": n, "box": ln.box, "label": ln.label, "text": ln.text, "why": ln.why}
                for ln in lines
                if ln.label in REMOVED
            ]
            if kind == "text" and not live and len(lines) > 2:
                self.issue("empty_page", n, None, "Every line of this page was taken for a running head or a number.", 2)
            rows = [x.box for x in lines if len(x.text) > 12 and not x.guessed]
            if kind == "text" and len(rows) > 2 and sum(b[3] - b[1] > 1.5 * (b[2] - b[0]) for b in rows) > 0.6 * len(rows):
                words = " ".join(x.text for x in live)
                turn = -90 if rows[0][0] < rows[-1][0] else 90
                self.figure(
                    {
                        "type": "figure",
                        "page": n,
                        "box": None,
                        "turn": turn,
                        "caption": words,
                        "alt": "",
                        "printed": self.printed.get(n, ""),
                    }
                )
                self.issue("sideways", n, None, "A page printed sideways, shown as a picture.", 3)
                continue
            if kind == "text" and scattered(live):
                words = live[-1].text if live[-1].caps else ""
                whole = {
                    "type": "figure",
                    "page": n,
                    "box": None,
                    "caption": words,
                    "alt": "",
                    "printed": self.printed.get(n, ""),
                }
                self.figure(whole)
                self.issue("drawing", n, None, "A map or drawing with names on it, shown as a picture.", 3)
                continue
            motto = [x for x in live if x.label == "epigraph"]
            if len(motto) > 2 and sum(x.text.strip("“\"'‘")[:1].isupper() for x in motto) > 0.8 * len(motto):
                for x in motto:
                    x.label = "verse"
            body_seen = 0
            drawn = [list(b) for b in (self.book.read_json("labels", f"{n:04d}.json", default={}) or {}).get("pictures", [])]
            under: dict | None = None  # a picture whose caption may come next
            told, words_under = captions_for(drawn, live)
            table: list[Line] = []
            for ln in [*(x for x in live if x.id not in told), None]:
                if table and (ln is None or ln.label != "table" or ln.col != table[-1].col or jumps(table[-1], ln)):
                    self.figure(
                        {
                            "type": "figure",
                            "page": n,
                            "table": True,
                            "caption": "",
                            "alt": " ".join(x.text for x in table),
                            "box": [
                                min(x.box[0] for x in table) - 20,
                                min(x.box[1] for x in table) - 12,
                                max(x.box[2] for x in table) + 20,
                                max(x.box[3] for x in table) + 12,
                            ],
                        }
                    )
                    self.issue(
                        "table",
                        n,
                        [
                            min(x.box[0] for x in table),
                            min(x.box[1] for x in table),
                            max(x.box[2] for x in table),
                            max(x.box[3] for x in table),
                        ],
                        "A table, shown as a picture of the page.",
                        3,
                    )
                    table, para = [], None
                if ln is None:
                    break
                for box in [b for b in drawn if b[3] <= ln.box[3] and not ln.guessed and (b[0] < ln.box[2] and ln.box[0] < b[2])]:
                    drawn.remove(box)
                    words = words_under.get(tuple(box), "")
                    under = {"type": "figure", "page": n, "box": box, "caption": words, "alt": "", "end": box[3]}
                    self.figure(under)
                if under and ln.label == "caption" and ln.box[1] - under["end"] < 4 * (ln.box[3] - ln.box[1]):
                    under["caption"] = f"{under['caption']} {ln.text}".strip()
                    under["end"] = ln.box[3]
                    continue
                if ln.label != "caption":
                    under = None
                if ln.why.startswith("unsure"):
                    self.issue(
                        "label",
                        n,
                        ln.box,
                        f"What is this line? Taken as: {ln.label.replace('_', ' ')}.",
                        2,
                        text=ln.text,
                        now=ln.label,
                    )
                mark = (
                    [{"page": pending_page, "n": n}] if pending_page and ln.label not in ("footnote", "table", "margin") else []
                )
                tokens = [{**t, "p": n} for t in ln.tokens]
                if ln.label == "footnote":
                    fresh = (starts_note(ln) or marked(ln, lines)) and (notes is None or self.next_note(ln, notes, lines))
                    if fresh or notes is None:
                        mark_text = (ln.tokens[0].get("ref") or ln.tokens[0].get("t", "").strip(".()")) if fresh else ""
                        notes = {"mark": mark_text, "page": n, "box": ln.box, "tokens": tokens[1:] if fresh else tokens}
                        notes["raised"] = "ref" in ln.tokens[0]
                        self.sections[-1]["raw_notes"].append(notes)
                    else:
                        if self.breaks(ln, above, notes, n):
                            notes["tokens"].append({"br": True})
                        self.run_on(notes["tokens"], tokens, n)
                    above = ln
                    continue
                if ln.label == "table":
                    table.append(ln)
                    continue
                if ln.label == "margin":
                    self.block({"type": "margin", "tokens": tokens, "page": n})
                    continue
                if ln.label in HEADS:
                    self.heading(ln, mark, tokens, n)
                    para, before, pending_page = None, None, None
                    continue
                if (
                    ln.label == "heading_continued"
                    and self.sections[-1]["blocks"]
                    and self.sections[-1]["blocks"][-1]["type"] == "heading"
                ):
                    self.sections[-1]["blocks"][-1]["lines"].append(mark + tokens)
                    para, pending_page = None, None
                    continue
                label = "body" if ln.label in ("heading_continued", "dedication") else ln.label
                start = self.starts(ln, before, para, label, body_seen == 0)
                if label == "entry":
                    start = ln.why != CARRIES_ON
                    if self.fix("split", ln, False) or self.fix("join", ln, False):
                        start = self.fix("split", ln, False)
                    if not start and before and para and before.short > 3 and re.match(r"\([A-Z]", ln.text):
                        said = next((t["t"] for t in reversed(para["tokens"]) if "t" in t), "")
                        if TERMINAL.search(said) and ln.short < 1:  # a remark under the list, not the end of its last entry
                            label, start = "body", True
                    first = next((t for t in tokens if "t" in t), None)
                    if first and first["t"] == ",":  # half of a worn ditto mark
                        first["t"] = "„"
                if label == "verse" and ln.why == TURN and para is not None and para["type"] == "verse" and para["lines"]:
                    self.run_on(para["lines"][-1]["tokens"], mark + tokens, n)  # the end of a line, turned over
                    pending_page = None
                    body_seen += 1
                    before = ln
                    continue
                if start or para is None:
                    para = {"type": {"body": "p"}.get(label, label), "tokens": [], "page": n, "box": ln.box}
                    if label == "verse":
                        para["lines"] = []
                    if (
                        label in ("quote", "verse")
                        and before is not None
                        and before.gap
                        and ln.gap > 1.5
                        and self.same_kind(label)
                    ):
                        para["apart"] = True
                    self.block(para)
                elif body_seen == 0 and label == "body":
                    self.joins.append(
                        {
                            "page": n,
                            "text": " ".join([t["t"] for t in para["tokens"] if "t" in t][-5:])
                            + " / "
                            + " ".join(ln.text.split()[:5]),
                        }
                    )
                if label == "verse":
                    para["lines"].append({"tokens": mark + tokens, "indent": ln.indent})
                elif label == "inscription":
                    para["tokens"] += [*([{"br": True}] if para["tokens"] else []), *mark, *tokens]
                elif mark and para["tokens"]:
                    first = next((i for i, t in enumerate(tokens) if "t" in t), 0)
                    last = next((t for t in reversed(para["tokens"]) if "t" in t), None)
                    at = first + 1 if last and re.search(r"[^\W\d_]-$", last["t"]) else 0
                    self.run_on(para["tokens"], tokens[:at] + mark + tokens[at:], n)
                else:
                    self.run_on(para["tokens"], mark + tokens, n)
                pending_page = None
                body_seen += 1
                before = ln
            for box in drawn:
                words = words_under.get(tuple(box), "")
                self.figure({"type": "figure", "page": n, "box": box, "caption": words, "alt": ""})
        self.finish()
        out = self.result = {
            "details": self.details,
            "sections": self.sections,
            "printed": {str(k): v for k, v in self.printed.items()},
        }
        self.check()
        return out

    def next_note(self, ln: Line, notes: dict, lines: list[Line]) -> bool:
        """A figure that opens a line of a note is a new note only if it follows on, or the text above has that mark:
        '335 b 8' may be part of a reference."""
        mark = ln.tokens[0].get("t", "").strip(".()")
        raised = notes.get("raised") or any(x.label == "footnote" and x.tokens and "ref" in x.tokens[0] for x in lines)
        if raised and POINT.match(ln.tokens[0].get("t", "")):
            return False  # (1), (2): the points of a note, where the notes themselves have raised marks
        if "ref" in ln.tokens[0] or not mark.isdigit():
            return True
        before = lines[: lines.index(ln)] if ln in lines else []
        if any(x.label == "footnote" and x.tokens and mark in (x.tokens[0].get("ref"), x.tokens[0].get("t")) for x in before):
            return False  # the page has its note 2 already, and this is '2 vols.'
        if any(t.get("ref") == mark for x in lines if x.label != "footnote" for t in x.tokens):
            return True
        return notes["page"] == ln.page and notes["mark"].isdigit() and int(mark) == int(notes["mark"]) + 1

    def breaks(self, ln: Line, above: Line | None, note: dict, n: int) -> bool:
        """Whether a line inside a note starts afresh: a new paragraph, a line of verse, or the prose after verse."""
        mine = [x for x in self.pages[n] if x.label == "footnote" and not x.guessed]
        if ln.guessed or above is None or sum(x.indent > 1 for x in mine) > 0.7 * len(mine):  # all hung under the first
            return False
        last = next((t["t"] for t in reversed(note["tokens"]) if "t" in t), "")
        if last.endswith("-"):
            return False
        if above.page == ln.page and above.short < 0.5 and above.indent < 1 and re.search(r"\w$", last):
            return False  # the line above is full and its sentence goes on
        if POINT.match(ln.tokens[0].get("t", "")) and ln.indent > 0.5:
            return True
        if POINT.match(above.tokens[0].get("t", "")) and ln.indent > above.indent + 1:  # a point that runs over its line
            return False
        if 0.6 < ln.indent <= 1 and TERMINAL.search(last):
            return True
        verse = above.page == ln.page and above.indent > 1 and not starts_note(above) and above.short > 1
        return 1 < ln.indent < 8 or verse

    def same_kind(self, label: str) -> bool:
        b = self.sections[-1]["blocks"]
        return bool(b) and b[-1]["type"] == label

    def starts(self, ln: Line, before: Line | None, para: dict | None, label: str, top: bool) -> bool:
        """Whether this line begins a new paragraph."""
        if para is None or para["type"] != {"body": "p"}.get(label, label) or before is None:
            return True
        if self.fix("split", ln, top):
            return True
        if self.fix("join", ln, top):
            return False
        if label == "verse":
            if ln.starts is not None:
                return ln.starts
            beside = before.page == ln.page and before.col == ln.col and jumps(before, ln)  # back up, to the verse alongside
            if (ln.page, ln.id) in self.stanzas:
                return self.stanzas[ln.page, ln.id]
            if ln.tokens[0].get("stanza") or top and abs(ln.indent - before.indent) > 6 and TERMINAL.search(before.text):
                return True
            ends = bool(re.search(r"[.!?:;][\"'”’)\]]*$", before.text))
            return not top and (ln.gap > (1.45 if ends else 2) or beside)
        if label in ("epigraph", "summary", "attribution", "ending", "caption", "inscription"):
            return label == "attribution" and before.page != ln.page
        last = next((t["t"] for t in reversed(para["tokens"]) if "t" in t), "")
        if last.endswith("-") and not last.endswith("--") and not last.endswith("—"):
            return False
        if label == "body" and ln.starts is False and before.page == ln.page and before.short < 3:
            return False  # no short last line above it, and seen on the page to carry on
        ended = bool(TERMINAL.search(last))
        narrow = before.page == ln.page and before.short > 4 and abs(before.short - ln.short) < 1 and not jumps(before, ln)
        if not ended and narrow or last.endswith(":") and ln.text[:1].islower():
            return False  # a narrow column beside another, and not the short last line of a paragraph
        blocks = self.sections[-1]["blocks"]
        under_head = len(blocks) > 1 and blocks[-1] is para and blocks[-2]["type"] == "heading"
        if label == "body" and under_head and before.short < 0.6 and before.indent < 1 and 1.8 < ln.indent < 6:
            if sum("t" in t for t in para["tokens"]) <= len(before.text.split()) + 1:
                return False  # set in beside a large first letter, after a line that happens to end in 'St.'
        # lists set as paragraphs: after a finished item, a line that opens with a year and a dash, a number or a ditto mark
        # is the next item, and so is a line hung out to the left of the text
        if (ended or last[-1:].isdigit()) and not ln.guessed and not before.guessed:
            if ITEM.match(ln.text) or (ln.indent < -0.8 and before.indent > ln.indent + 0.8 and before.page == ln.page):
                return True
        if ln.guessed or before.guessed:
            return ended and before.short > 4
        # the space above counts only between two lines that follow one another down the page, in this page's own line steps:
        # not across a column break, a picture or a heading, and not on a page set in larger type
        pitch = self.pitch.get(ln.page, 0)
        local = (ln.box[3] - before.box[3]) / pitch if pitch and ln.page == before.page else 0.0
        if not top and ln.gap > 1.6 and 1.6 < local < 4 and ended:
            return True
        first_word = len(ln.text.split()[0]) / 2 if ln.text.split() else 2
        if re.search(r":\s?[—–-]*$", last) and before.short > first_word + 3 and re.match(r"[\"“‘' ]*[A-Z]", ln.text):
            return True  # what the colon led up to, on a line of its own
        base = before.indent if label == "quote" else 0.0
        if label == "quote" and before.indent > ln.indent + 0.7:
            base = ln.indent
        return (
            ln.indent - base > self.indent
            and (ended or before.short > 1.5 or ln.indent - base < 3.5)
            and not (not ended and before.short < 0.6)
            or (ended and before.short > first_word + 3)
        )

    # sections, headings, notes

    def section(self, kind: str, title: str) -> dict:
        if self.sections and not self.sections[-1]["blocks"] and not self.sections[-1]["raw_notes"]:
            self.sections.pop()
        self.sections.append({"type": kind, "title": title, "blocks": [], "raw_notes": [], "notes": []})
        return self.sections[-1]

    def block(self, b: dict) -> None:
        self.sections[-1]["blocks"].append(b)

    def figure(self, b: dict) -> None:
        box, widths = b.get("box"), sorted(ln.box[2] - ln.box[0] for ln in self.pages.get(b["page"], []) if ln.label != "caption")
        if box and widths and not b.get("table"):  # a small portrait stays small beside the width of a full line
            b["share"] = round(min(1.0, (box[2] - box[0]) / max(1, widths[int(0.9 * (len(widths) - 1))])), 2)
        """Never in the middle of a sentence: the paragraph being built carries on after it."""
        self.block(b)

    def heading(self, ln: Line, mark: list, tokens: list, n: int) -> None:
        level = HEADS[ln.label]
        blocks = self.sections[-1]["blocks"]
        if (
            blocks
            and blocks[-1]["type"] == "heading"
            and blocks[-1]["level"] == level
            and blocks[-1]["page"] == n
            and ln.gap < 5
            and (HEADING.match(" ".join(t.get("t", "") for t in blocks[-1]["lines"][-1])) or level == 1)
            and not self.half_title(blocks[-1])
        ):
            blocks[-1]["lines"].append(mark + tokens)
            return
        lone = blocks and blocks[0]["type"] == "heading" and len(blocks) > 1
        lone = lone and all(b["type"] in ("epigraph", "attribution", "verse", "quote") for b in blocks[1:])
        if level == 1 and lone and BARE.fullmatch(" ".join(t["t"] for x in blocks[0]["lines"] for t in x if "t" in t).strip()):
            self.sections[-1]["named_later"] = True
        elif level == 1:
            self.section("chapter", "")
        self.block({"type": "heading", "level": level, "lines": [mark + tokens], "page": n, "box": ln.box})

    def half_title(self, b: dict) -> bool:
        """The book's own title, printed again above its first part."""
        said = letters([t["t"] for x in b["lines"] for t in x if "t" in t])
        return len(said) > 5 and said == letters([self.details.get("title", "")])

    def index(self, lines: list[Line], page_mark: str | None) -> None:
        if self.sections[-1]["type"] != "index":
            self.section("index", "Index")
        live = [ln for ln in lines if ln.label not in REMOVED]
        mid = (min(ln.box[0] for ln in live) + max(ln.box[2] for ln in live)) / 2 if live else 0
        sides = [[ln.box[0] for ln in live if (ln.box[0] > mid) == side] for side in (False, True)]
        lefts = [sorted(s)[len(s) // 10] if s else 0 for s in sides]
        mark = [{"page": page_mark, "n": live[0].page}] if page_mark and live else []
        for ln in live:
            if letters([ln.text]) == "index":
                continue
            hang = ln.box[0] - lefts[ln.box[0] > mid] > 22
            blocks = self.sections[-1]["blocks"]
            if hang and blocks and blocks[-1]["type"] == "entry":
                self.run_on(blocks[-1]["tokens"], [dict(t) for t in ln.tokens], ln.page)
            else:
                self.block({"type": "entry", "tokens": mark + [dict(t) for t in ln.tokens], "page": ln.page})
                mark = []

    def finish(self) -> None:
        if not self.sections[-1]["blocks"]:
            self.sections.pop()
        long_s = self.book.settings["long_s"]
        # a note's tail on the next page may have landed in the next section; numbers are per section
        self.notes_by_marks()
        for s in self.sections:
            self.match_notes(s)
            first = True
            for b in s["blocks"]:
                if b["type"] == "heading":
                    self.title_of(s, b)
                    first = True
                elif b["type"] == "verse":
                    for v in b["lines"]:
                        v["tokens"] = typeset(v["tokens"], long_s)
                    low = min((v["indent"] for v in b["lines"]), default=0)
                    for v in b["lines"]:
                        v["step"] = min(4, max(0, round((v.pop("indent") - low) / 1.5)))
                elif "tokens" in b:
                    if b["type"] == "p" and first:
                        self.opening_capitals(b["tokens"])
                        first = False
                    b["tokens"] = typeset(b["tokens"], long_s)
            for note in s["notes"]:
                note["tokens"] = typeset(note["tokens"], long_s)
            del s["raw_notes"]
        for s in self.sections:  # old figures: a 1 drawn like a small capital I, known by the 2 that follows it
            for level in (2, 3):
                row = [b for b in s["blocks"] if b["type"] == "heading" and b["level"] == level and b.get("number")]
                for b, c in zip(row, row[1:], strict=False):
                    if b["number"] == "I" and c["number"] == "2":
                        b.update(number="1", text=f"1{b['text'][1:]}")
        self.sections = [s for s in self.sections if s["blocks"]]
        for i, s in enumerate(self.sections):
            head = next((b for b in s["blocks"] if b["type"] == "heading"), None)
            s["id"] = f"s{i + 1:03d}"
            if s["type"] == "chapter":
                bare = (head or {}).get("text", s["title"]).lower()
                s["type"] = next(
                    (t for t, pattern in TYPES if re.match(rf"(general |author.s |the )?({pattern})\b", bare)), "chapter"
                )

    def opening_capitals(self, tokens: list[dict]) -> None:
        """The first words of a chapter are often set in capitals for show."""
        words = [t for t in tokens if "t" in t]
        for i, t in enumerate(words[:10]):
            bare = re.sub(r"[\W_]", "", t["t"])
            if not bare.isupper() or (
                len(bare) == 1 and i > 0 and not (i + 1 < len(words) and re.sub(r"[\W_]", "", words[i + 1]["t"]).isupper())
            ):
                if not (i == 0 and bare.isupper()):
                    break
            if len(bare) > 1:
                t["t"] = self.normal_case(t["t"])
            if i == 0:
                t["t"] = capital(t["t"])

    def title_of(self, s: dict, b: dict) -> None:
        """Split a heading into its number and its name: 'Chapter I' and 'The Problem of St. Francis'."""
        for x, y in zip(b["lines"], b["lines"][1:], strict=False):
            first = next((i for i, t in enumerate(y) if "t" in t), None)
            if x and first is not None and re.search(r"\w-$", x[-1].get("t", "")):
                x[-1] = self.hyphen(x[-1], y.pop(first), b["page"])
        b["lines"] = [x for x in b["lines"] if x]
        raw = ["".join(" " * t["sp"] + t["t"] for t in typeset(x, "modern") if "t" in t).strip() for x in b["lines"]]
        marks = [t for x in b["lines"] for t in x if "page" in t]
        refs = [t for x in b["lines"] for t in x if "ref" in t]
        text = " ".join(raw).strip()
        m = HEADING.match(text) if b["level"] == 1 else None
        number, name = "", text
        if m and m.group(2) and (again := re.match(r"\W*\(continued\)", text[m.end() :], re.I)):
            number, name = text[: m.end() + again.end()], text[m.end() + again.end() :].strip(" .:—-")
        elif m and m.group(2):
            number, name = text[: m.end()].strip(" .:—-"), text[m.end() :].strip(" .:—-")
        elif b["level"] == 1 and (k := next((k for k, x in enumerate(raw[1:], 1) if BARE.fullmatch(x)), 0)):
            # 'The Fifth Mansions', 'Chapter I', and what the chapter is about
            number, name = ", ".join(x.strip(" .") for x in raw[: k + 1]), " ".join(raw[k + 1 :])
        elif len(raw) > 1 and is_number(raw[0].strip(" .")):
            number, name = raw[0].strip(" ."), " ".join(raw[1:])
        else:
            m2 = re.match(r"^([IVXLC]+|\d{1,2})[.:—\s]\s*(?=\S)", text)
            if b["level"] == 1 and m2 and len(text) > m2.end():
                number, name = m2.group(1), text[m2.end() :].strip()
        number, name = title_case(number), title_case(name)
        name = name[:-1] if name.endswith(".") and not name.endswith("..") and len(re.findall(r"\.(?!—)", name)) == 1 else name
        b.update(number=number, name=name, text=": ".join(x for x in (number, name) if x), marks=marks, refs=refs)
        del b["lines"]
        if b["level"] == 1 and not s["title"]:
            s["title"] = b["text"]
        elif b["level"] == 1 and s.pop("named_later", False):
            s["title"] = f"{s['title']}: {b['text']}"

    def notes_by_marks(self) -> None:
        """Where a chapter begins halfway down a page, the notes at the foot belong to both: each goes where its mark is."""
        marks = [
            {
                (t.get("p"), t["ref"])
                for b in s["blocks"]
                for ts in [*b.get("lines", []), b.get("tokens", [])]
                for t in (ts["tokens"] if isinstance(ts, dict) else ts)
                if "ref" in t
            }
            for s in self.sections
        ]
        for k, s in enumerate(self.sections):
            for x in list(s["raw_notes"]):
                at = (x["page"], x["mark"])
                home = next((i for i in range(k - 1, -1, -1) if at in marks[i]), None)
                if at not in marks[k] and home is not None:
                    s["raw_notes"].remove(x)
                    self.sections[home]["raw_notes"].append(x)

    def match_notes(self, s: dict) -> None:
        """Pair each mark in the text with a note of the same page, in order."""
        notes = s["raw_notes"]
        places = [
            (ts, i)
            for b in s["blocks"]
            for ts in (
                [v["tokens"] for v in b["lines"]]
                if b["type"] == "verse"
                else b.get("lines", []) or [b["tokens"]]
                if "tokens" in b or "lines" in b
                else []
            )
            for i, t in enumerate(ts)
            if "ref" in t
        ]
        used: set[int] = set()
        number = 0
        printed = [int(x["mark"]) if x["mark"].isdigit() else 0 for x in notes]
        # numbers that run on through the book are kept as printed; stars, and numbers that begin again on each page, are not
        keep = bool(printed) and printed[0] > 0 and all(a < b for a, b in zip(printed, printed[1:], strict=False))
        page = None
        for ts, i in places:
            t = ts[i]
            page = t.get("p", page)
            found = next((k for k, x in enumerate(notes) if k not in used and x["page"] == page and x["mark"] == t["ref"]), None)
            if found is None:  # one mark and one note left on the page belong together, whatever sign was read
                spare = [k for k, x in enumerate(notes) if k not in used and x["page"] == page]
                open_marks = [1 for us, j in places if "ref" in us[j] and us[j].get("p", page) == page]
                found = spare[0] if len(spare) == len(open_marks) == 1 else None
            if found is None:
                ts[i] = {"lost_ref": t["ref"], "p": page}
                self.issue("note_mark", page, None, f"The mark '{t['ref']}' on this page has no note.", 2)
                continue
            used.add(found)
            number = printed[found] if keep else number + 1
            ts[i] = {"note": number, "p": page}
            s["notes"].append(
                {"number": number, "mark": t["ref"], "foot": notes[found]["mark"], "page": page, "tokens": notes[found]["tokens"]}
            )
        for k, x in enumerate(notes):
            if k not in used:
                number = printed[k] if keep else number + 1
                s["notes"].append({"number": number, "mark": x["mark"], "page": x["page"], "tokens": x["tokens"], "alone": True})
                self.issue(
                    "note_alone",
                    x["page"],
                    x["box"],
                    f"The note '{x['mark'] or '(no mark)'}' has no mark in the text.",
                    2,
                    text=" ".join(t.get("t", "") for t in x["tokens"])[:120],
                )
        self.run_of_numbers(s, places)
        for b in s["blocks"]:  # a mark that led nowhere is not shown
            if "tokens" in b:
                b["tokens"] = [t for t in b["tokens"] if "lost_ref" not in t]

    def run_of_numbers(self, s: dict, places: list[tuple[list[dict], int]]) -> None:
        """Notes numbered through the book keep their printed numbers. The figures are tiny, and 13 is easily read as 18, so
        the run decides: most of the notes must fit it, by the mark in the text or the one at the foot."""
        notes = s["notes"]
        if len(notes) < 2 or any(x.get("alone") for x in notes):
            return
        value = lambda m: int(m) if m.isdigit() else -999  # noqa: E731
        starts = collections.Counter(v for k, x in enumerate(notes) for v in {value(x["mark"]) - k, value(x["foot"]) - k})
        start = max(starts, key=lambda v: starts[v])
        if start < 1 or starts[start] < max(2, 0.7 * len(notes)):
            return
        new = {x["number"]: start + k for k, x in enumerate(notes)}
        for ts, i in places:
            if "note" in ts[i]:
                ts[i]["note"] = new[ts[i]["note"]]
        for x in notes:
            x["number"] = new[x["number"]]

    # checks

    def check(self) -> None:
        loose = [ln for lines in self.pages.values() for ln in lines if ln.why == UNCHECKED]
        if loose:
            self.issue(
                "labels_unchecked",
                loose[0].page,
                None,
                f"{len(loose)} lines, mostly headings and verse, were told apart by rules alone. Run the book again without "
                "'free' to have them checked.",
                2,
            )
        if not self.sections:
            self.issue("no_text", self.scope[0]["n"], None, "No text was found in this book.", 1)
        heads = {s["title"]: s for s in self.sections if s["title"]}
        for s in self.sections:
            words = sum(len(b.get("tokens", [])) + sum(len(v["tokens"]) for v in b.get("lines", [])) for b in s["blocks"])
            if s["type"] == "chapter" and s["title"] and words < 25 and letters([s["title"]]) != letters([self.details["title"]]):
                self.issue(
                    "short_chapter", s["blocks"][0]["page"], s["blocks"][0].get("box"), f"'{s['title']}' has almost no text.", 2
                )
            for a, b in zip(s["blocks"], s["blocks"][1:], strict=False):
                if a["type"] == b["type"] == "p":
                    last = next((t["t"] for t in reversed(a["tokens"]) if "t" in t), "")
                    first = next((t["t"] for t in b["tokens"] if "t" in t), "")
                    if first[:1].islower() and not TERMINAL.search(last):
                        self.issue(
                            "broken_paragraph",
                            b["page"],
                            b["box"],
                            f"Does '{first}' carry on the sentence before it?",
                            3,
                            text=f"{last} / {first}",
                        )
        listed = self.contents()
        every = [b["text"] for s in self.sections for b in s["blocks"] if b["type"] == "heading"]
        for b in (b for s in self.sections for b in s["blocks"]):  # a list of illustrations names the captions
            said = b.get("caption") or (b.get("tokens") if b["type"] == "caption" else None) or ""
            every.append(said if isinstance(said, str) else " ".join(t["t"] for t in said if "t" in t))
        for title, page in listed:
            near = [h for h in [*heads, *(t for t in every if t)] if fuzz.partial_ratio(letters([title]), letters([h])) > 85]
            here = [s for s in self.sections if s["title"] and page and self.printed.get(s["blocks"][0]["page"]) == page]
            if (
                not near
                and len(here) == 1
                and re.fullmatch(r"(?i)(chapter|book|part|section|lecture|letter)\s+\w+\.?", here[0]["title"])
            ):
                here[0]["listed"] = title  # the chapter has only a number over it; its name stands in the book's own contents
                continue
            if not near:
                self.issue(
                    "contents",
                    next((p["n"] for p in self.scope if self.printed.get(p["n"]) == page), self.scope[0]["n"]),
                    None,
                    f"The printed contents list '{title}'{f' on page {page}' if page else ''}, but no such heading was found.",
                    2,
                )
        self.listed = listed

    def contents(self) -> list[tuple[str, str]]:
        """Titles and pages from the printed table of contents."""
        out, waiting = [], ""
        for p in self.scope:
            if p["kind"] != "contents":
                continue
            for ln in self.pages.get(p["n"], []):
                text = re.sub(r"(\s*[.·…]\s*){2,}", " ", ln.text).strip()
                if letters([text]) in ("contents", "page", "chapter", "chap", "chappage") or is_number(text):
                    continue
                m = re.match(r"^(.*?)[\s.]+(\d{1,4}|[ivxlc]{1,6})$", text)
                if m and len(letters([m.group(1)])) > 2:
                    title = f"{waiting[:-1]}{m.group(1)}" if waiting.endswith("-") else f"{waiting} {m.group(1)}"
                    title = re.sub(r"^([IVXLC]+|\d{1,2})[.\s]+", "", title.strip()).strip(" .")
                    out.append((title_case(title), m.group(2)))
                    waiting = ""
                elif not HEADING.match(text):
                    waiting = text if len(text) < 60 else ""
        return out


def assemble(book: Book) -> Assembler:
    a = Assembler(book)
    book.write_json(a.build(), "book.json")
    return a
