"""Stage 6: lines into a book. Paragraphs, hyphens, notes, chapters, and the checks that joining did no harm."""

from __future__ import annotations

import collections
import hashlib
import re

from rapidfuzz import fuzz

from .. import corrections
from ..book import Book
from ..read import in_scope
from ..text import EDGE, is_number, key, known, letters
from .label import CARRIES_ON, HEADING, REMOVED, UNCHECKED, starts_note
from .measure import Line, load
from .typography import capital, clean, title_case, typeset

TERMINAL = re.compile(r"[.!?:][\"'”’)\]]*$")
HEADS = {"chapter_heading": 1, "section_heading": 2, "sub_heading": 3}
APART = {"quote", "verse", "epigraph", "attribution", "ending", "caption", "table", "margin", "entry"}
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


def captions_of(drawn: list[list[int]], lines: list[Line]) -> dict[str, list[int]]:
    """Which picture each caption line stands under, by its place: across two columns it is not next in reading order."""
    out: dict[str, list[int]] = {}
    for ln in sorted((x for x in lines if x.label == "caption" and not x.guessed), key=lambda x: x.box[1]):
        tall = ln.box[3] - ln.box[1]
        over = [b for b in drawn if b[0] < ln.box[2] and ln.box[0] < b[2] and -tall < ln.box[1] - b[3] < 9 * tall]
        if over:
            out[ln.id] = max(over, key=lambda b: b[3])
    return out


class Assembler:
    def __init__(self, book: Book):
        self.book = book
        self.scope = in_scope(book)
        self.fixes = corrections.load(book)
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
        self.texts: dict[int, dict] = {}
        for p in self.scope:
            t = book.read_json("text", f"{p['n']:04d}.json")
            if t:
                self.texts[p["n"]] = t
                self.pages[p["n"]] = load(t)
        self.accepted = {c.was for c in self.fixes if c.action == "accept"}
        self.words_and_labels()
        self.vocabulary()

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
            saved = {x["id"]: x for x in (self.book.read_json("labels", f"{n:04d}.json", default={}) or {}).get("lines", [])}
            for ln in lines:
                x = saved.get(ln.id)
                if x:
                    ln.label, ln.why, ln.size, ln.indent, ln.short, ln.gap = (
                        x[k] for k in ("label", "why", "size", "indent", "short", "gap")
                    )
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
                hit[0][1].update(t=c.now, s="human")
                for _, t in hit[1:]:
                    t.update(t="", s="human")
                self.human |= {t["d"] for _, t in hit if "d" in t}
                for ln, _ in hit:
                    ln.tokens = [t for t in ln.tokens if "ref" in t or t["t"]]
            elif c.action == "label":
                for ln in lines:
                    if corrections.overlap(ln.box, place) > 0.5:
                        ln.label, ln.why = ("running_head" if c.now == "remove" else c.now), "a person"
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
            for ln in lines:
                words = [t["t"] for t in ln.tokens if "t" in t]
                for w in words[1:-1] if len(words) > 2 else []:
                    bare = clean(w, "modern").strip(EDGE + "“”‘’—")
                    self.vocab[bare.lower()] += 1
                    if not ln.caps:
                        self.forms[bare.lower()][bare] += 1

    def normal_case(self, w: str) -> str:
        bare = w.strip(EDGE + "“”‘’—")
        forms = self.forms.get(bare.lower())
        best = max((f for f in forms if not f.isupper() or len(f) == 1), key=lambda f: forms[f], default=None) if forms else None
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
        elif known(joined) and not re.match(r"[A-Z]", tail):
            keep, why = False, "a word list"
        elif (
            re.match(r"[A-Z]", tail)
            or "-" in key(head)
            or known(bare)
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
        if (
            last is not None
            and first is not None
            and re.search(r"[^\W\d_]-$", tokens[last]["t"])
            and re.match(r"[“\"'(]?\w", more[first]["t"])
        ):
            tokens[last] = self.hyphen(tokens[last], more.pop(first), tokens[last].get("p", page))
        tokens += more

    def fix(self, action: str, ln: Line, first_on_page: bool) -> bool:
        return any(
            c.action == action and c.page == ln.page and (corrections.overlap(ln.box, c.box) > 0.5 if c.box else first_on_page)
            for c in self.fixes
        )

    def build(self) -> dict:
        self.section("frontmatter", "")
        para: dict | None = None
        before: Line | None = None
        notes: dict | None = None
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
            if kind in ("dedication", "epigraph") and any(ln.label == "body" for ln in lines):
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
            body_seen = 0
            drawn = [list(b) for b in (self.book.read_json("labels", f"{n:04d}.json", default={}) or {}).get("pictures", [])]
            under: dict | None = None  # a picture whose caption may come next
            told = captions_of(drawn, live)
            table: list[Line] = []
            for ln in [*(x for x in live if x.id not in told), None]:
                if table and (ln is None or ln.label != "table" or ln.col != table[-1].col):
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
                    words = " ".join(x.text for x in live if told.get(x.id) == box)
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
                    fresh = starts_note(ln)
                    if fresh or notes is None:
                        mark_text = (ln.tokens[0].get("ref") or ln.tokens[0].get("t", "").strip(".()")) if fresh else ""
                        notes = {"mark": mark_text, "page": n, "box": ln.box, "tokens": tokens[1:] if fresh else tokens}
                        self.sections[-1]["raw_notes"].append(notes)
                    else:
                        self.run_on(notes["tokens"], tokens, n)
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
                words = " ".join(x.text for x in live if told.get(x.id) == box)
                self.figure({"type": "figure", "page": n, "box": box, "caption": words, "alt": ""})
        self.finish()
        out = self.result = {
            "details": self.details,
            "sections": self.sections,
            "printed": {str(k): v for k, v in self.printed.items()},
        }
        self.check()
        return out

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
            return not top and ln.gap > 1.45
        if label in ("epigraph", "attribution", "ending", "caption"):
            return False
        last = next((t["t"] for t in reversed(para["tokens"]) if "t" in t), "")
        if last.endswith("-") and not last.endswith("--") and not last.endswith("—"):
            return False
        ended = bool(TERMINAL.search(last))
        if ln.guessed or before.guessed:
            return ended and before.short > 4
        if not top and ln.gap > 1.6 and ended:
            return True
        first_word = len(ln.text.split()[0]) / 2 if ln.text.split() else 2
        base = before.indent if label == "quote" else 0.0
        if label == "quote" and before.indent > ln.indent + 0.7:
            base = ln.indent
        return (
            ln.indent - base > 0.75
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
        ):
            blocks[-1]["lines"].append(mark + tokens)
            return
        if level == 1:
            self.section("chapter", "")
        self.block({"type": "heading", "level": level, "lines": [mark + tokens], "page": n, "box": ln.box})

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
        raw = [" ".join(t["t"] for t in typeset(x, "modern") if "t" in t) for x in b["lines"]]
        marks = [t for x in b["lines"] for t in x if "page" in t]
        refs = [t for x in b["lines"] for t in x if "ref" in t]
        text = " ".join(raw).strip()
        m = HEADING.match(text) if b["level"] == 1 else None
        number, name = "", text
        if m and m.group(2):
            number, name = text[: m.end()].strip(" .:—-"), text[m.end() :].strip(" .:—-")
        elif b["level"] == 1 and len(raw) > 1 and is_number(raw[0]):
            number, name = raw[0].strip(" ."), " ".join(raw[1:])
        else:
            m2 = re.match(r"^([IVXLC]+|\d{1,2})[.:—\s]\s*(?=\S)", text)
            if b["level"] == 1 and m2 and len(text) > m2.end():
                number, name = m2.group(1), text[m2.end() :].strip()
        number, name = title_case(number), title_case(name)
        name = name[:-1] if name.endswith(".") and not name.endswith("..") and name.count(".") == 1 else name
        b.update(number=number, name=name, text=": ".join(x for x in (number, name) if x), marks=marks, refs=refs)
        del b["lines"]
        if b["level"] == 1 and not s["title"]:
            s["title"] = b["text"]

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
            number += 1
            ts[i] = {"note": number, "p": page}
            s["notes"].append({"number": number, "mark": t["ref"], "page": page, "tokens": notes[found]["tokens"]})
        for k, x in enumerate(notes):
            if k not in used:
                number += 1
                s["notes"].append({"number": number, "mark": x["mark"], "page": x["page"], "tokens": x["tokens"], "alone": True})
                self.issue(
                    "note_alone",
                    x["page"],
                    x["box"],
                    f"The note '{x['mark'] or '(no mark)'}' has no mark in the text.",
                    2,
                    text=" ".join(t.get("t", "") for t in x["tokens"])[:120],
                )
        for b in s["blocks"]:  # a mark that led nowhere is not shown
            if "tokens" in b:
                b["tokens"] = [t for t in b["tokens"] if "lost_ref" not in t]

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
            if s["type"] == "chapter" and s["title"] and words < 25:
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
        for title, page in listed:
            near = [h for h in heads if fuzz.partial_ratio(letters([title]), letters([h])) > 85]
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
                    title = re.sub(r"^([IVXLC]+|\d{1,2})[.\s]+", "", m.group(1)).strip(" .")
                    out.append((title_case(f"{waiting} {title}".strip()), m.group(2)))
                    waiting = ""
                elif not HEADING.match(text):
                    waiting = text if len(text) < 60 else ""
        return out


def assemble(book: Book) -> Assembler:
    a = Assembler(book)
    book.write_json(a.build(), "book.json")
    return a
