"""The quality report as data: how far to trust this book, and what is left for a person to look at."""

from __future__ import annotations

import collections
import json
from typing import Any

from .. import __version__, corrections
from ..book import Book
from ..structure.assemble import Assembler
from ..structure.label import NO_TEXT
from ..text import key

ASK = {
    "missing": "These words are in the second reading only. Are they on the page?",
    "unsupported": "These words are in the first reading only. Are they on the page?",
    "garbled": "The two readings of this passage are too different to settle.",
    "number": "Which number is printed?",
    "word": "Which word is printed?",
}
RISK = {"missing": 1, "unsupported": 1, "garbled": 1, "word": 2, "number": 2}


def context_of(t: dict, d: dict) -> tuple[str, str]:
    for ln in t["lines"]:
        for i, x in enumerate(ln["tokens"]):
            if x.get("d") == d["id"]:
                words = ln["tokens"]
                return " ".join(w.get("t", "") for w in words[max(0, i - 5) : i]), " ".join(
                    w.get("t", "") for w in words[i + 1 : i + 6]
                )
    return "", ""


def review_items(a: Assembler) -> list[dict]:
    """Everything a person should look at, riskiest first. Settling one writes a row in the corrections file."""
    out = list(a.issues)
    for n, t in a.texts.items():
        left_out = {d for ln in a.pages.get(n, []) if ln.label in NO_TEXT for x in ln.tokens if (d := x.get("d"))}
        if t["kind"] in ("title", "imprint", "contents", "illustrations_list"):  # not in the ebook, which has its own
            continue
        for d in t["diffs"]:
            if (
                not (d.get("worn") or d.get("kept"))
                and (d["how"] not in ("ask", "review", "unused") or d["id"] in left_out or d.get("answer") in ("first", "second"))
                or d["id"] in a.human
                or d["id"] in a.accepted
            ):
                continue
            before, after = context_of(t, d)
            why = ASK[d["kind"]]
            if d.get("worn"):
                why = f"The print looks like “{d['worn']}”. This was taken for worn type and “{d.get('used', '')}” kept. Is it a misprint?"
            elif d.get("kept"):
                why = "The judge did not find all of these words in the print. They were kept, because only a person may take words out."
            elif d.get("answer") == "neither":
                why = "Neither reading matched the print; the judge read it a third way. Is that right?"
            out.append(
                {
                    "id": d["id"],
                    "kind": "word" if d["kind"] == "number" else d["kind"],
                    "page": n,
                    "printed": a.printed.get(n, ""),
                    "box": d["box"],
                    "strip": d["strip"],
                    "question": why,
                    "risk": 1 if d.get("worn") else RISK[d["kind"]] + (d.get("answer") == "neither"),
                    "now": d.get("used", ""),
                    "candidates": [" ".join(d["first"]), " ".join(d["second"])] + ([d["text"]] if d.get("text") else []),
                    "before": before,
                    "after": after,
                }
            )
    return sorted(out, key=lambda x: (x["risk"], x["page"]))


def make(a: Assembler, checks: dict, files: dict[str, str]) -> dict[str, Any]:
    book: Book = a.book
    states: collections.Counter[str] = collections.Counter()
    for t in a.texts.values():
        states.update(x.get("s", "single") for ln in t["lines"] for x in ln["tokens"] if "t" in x and key(x["t"]))
    words = sum(states.values())
    diffs = [(n, d) for n, t in a.texts.items() for d in t["diffs"]]
    audit = book.read_json("decisions", "audit.json", default=[])
    ruled = [d for _, d in diffs if d.get("audit")]
    labels: collections.Counter[str] = collections.Counter(ln.label for lines in a.pages.values() for ln in lines)
    items = review_items(a)
    spend: collections.Counter[str] = collections.Counter()
    for row in book.path("spend.jsonl").read_text(encoding="utf-8").splitlines() if book.path("spend.jsonl").exists() else []:
        r = json.loads(row)
        spend[r["engine"]] += r["usd"]
    kinds = collections.Counter(i["kind"] for i in items)
    return {
        "rebind": __version__,
        "book": book.id,
        "details": a.details,
        "source": {k: v for k, v in book.config["source"].items() if k != "ref" or not str(v).startswith("/")},
        "pages": {
            "images": len(book.pages),
            "in_book": len(a.scope),
            "read": len(a.texts),
            "left_out": [{"page": p["n"], "kind": p["kind"]} for p in a.scope if p["n"] not in a.texts],
        },
        "words": {
            "total": words,
            "agreed": states["agreed"] + states["format"] + states["marker"],
            "rule": states["rule"],
            "settled": states["settled"],
            "human": states["human"],
            "one_reading": states["single"],
            "not_in_book": states["unused"],
        },
        "differences": dict(collections.Counter(d["kind"] for _, d in diffs)),
        "decisions": dict(collections.Counter(d.get("answer") or d["how"] for _, d in diffs)),
        "changed": [
            {"page": n, "was": " ".join(d["first"]), "now": d.get("used", ""), "box": d["box"]}
            for n, d in diffs
            if d.get("answer") in ("second", "neither")
        ],
        "audit": {
            "lines": len(audit),
            "wrong": sum(x["wrong"] for x in audit),
            "unclear": sum(x["unclear"] for x in audit),
            "words": sum(len(x["text"].split()) for x in audit),
            "found": [x for x in audit if x["wrong"]],
            "rules": len(ruled),
            "rules_wrong": sum(d.get("answer") not in (d.get("ruled", "first"), "none") for d in ruled),
        },
        "review": items,
        "flags": [
            f"{n} items of the kind '{k}': this many points at a fault in Rebind, not at work for you."
            for k, n in kinds.items()
            if n > max(25, 0.1 * len(a.scope))
        ],
        "outline": [
            {"title": b["text"], "level": b["level"], "page": b["page"], "printed": a.printed.get(b["page"], "")}
            for s in a.sections
            for b in s["blocks"]
            if b["type"] == "heading"
        ],
        "printed_contents": a.listed,
        "notes": sum(len(s["notes"]) for s in a.sections),
        "labels": dict(labels),
        "removed": a.removed,
        "joins": a.joins,
        "hyphens": a.hyphens,
        "corrections": len(corrections.load(book)),
        "validation": checks,
        "files": files,
        "engines": {
            "first": dict(collections.Counter(t["reader"] for t in a.texts.values())),
            "second": dict(
                collections.Counter(f"{r['engine']} {r['model']}".strip() for n in a.texts if (r := book.reading("second", n)))
            ),
        },
        "cost_usd": {k: round(v, 4) for k, v in spend.items()},
        "total_usd": round(sum(spend.values()), 4),
    }
