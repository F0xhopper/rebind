"""The report as one HTML file that opens anywhere: no scripts from elsewhere, pictures inside it."""

from __future__ import annotations

import base64
import io
from html import escape as e

from PIL import Image, ImageDraw

from ..book import Book

CSS = """:root{color-scheme:light dark;--ink:#22201d;--dim:#6b655d;--line:#d8d2c6;--bg:#faf8f3;--mark:#9a3412}
@media(prefers-color-scheme:dark){:root{--ink:#e9e4da;--dim:#a39c90;--line:#45413b;--bg:#1c1a18;--mark:#f0a070}}
body{font:16px/1.55 Georgia,serif;color:var(--ink);background:var(--bg);max-width:52rem;margin:2.5rem auto;padding:0 1.2rem}
h1{font-size:1.7rem;font-weight:normal;margin:0}h2{font-size:1.2rem;margin:2.6rem 0 .6rem;border-bottom:1px solid var(--line);padding-bottom:.3rem}
.dim,small{color:var(--dim)}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:.3rem .8rem .3rem 0;vertical-align:top;border-bottom:1px solid var(--line)}
td.n{text-align:right;font-variant-numeric:tabular-nums}.item{margin:1.4rem 0;padding-bottom:1.2rem;border-bottom:1px solid var(--line)}
.item img{max-width:100%;border:1px solid var(--line);display:block;margin:.5rem 0}b.now{color:var(--mark);font-weight:bold}
code{font-size:.8rem;background:color-mix(in srgb,var(--ink) 8%,transparent);padding:.1rem .3rem;word-break:break-all}details{margin:.6rem 0}summary{cursor:pointer}.big{font-size:1.25rem;margin:1rem 0}"""


LABEL_FOR = {
    "verse": "verse",
    "heading_lost": "section_heading",
    "heading_false": "body",
    "note_false": "body",
    "note_lost": "footnote",
}


def cut(book: Book, n: int, strip: list[int] | None, box: list[int] | None, width: int = 760) -> str:
    """A picture of the place in question, with the doubtful words outlined."""
    with Image.open(book.image(n)) as im:
        im = im.convert("RGB")
        s = strip or box
        if s:
            tall = max(24, min(160, s[3] - s[1]))
            area = (max(0, s[0] - 30), max(0, s[1] - tall), min(im.width, s[2] + 30), min(im.height, s[3] + tall))
        else:
            area = (0, 0, im.width, im.height // 3)
        if box and box[2] >= box[0] and box[3] >= box[1]:
            ImageDraw.Draw(im).rectangle([box[0] - 5, box[1] - 5, box[2] + 5, box[3] + 5], outline=(190, 60, 20), width=4)
        part = im.crop(area)
    part.thumbnail((width, 700), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    part.save(buf, "JPEG", quality=70)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def pct(a: int, b: int) -> str:
    return f"{100 * a / max(1, b):.2f}%"


def html(book: Book, r: dict) -> str:
    w, au, d = r["words"], r["audit"], r["details"]
    todo = r["review"]
    rows = [
        ("Read the same by two programs", w["agreed"]),
        ("Settled by looking at the page again", w["settled"]),
        ("Settled by a rule", w["rule"]),
        ("Settled by a person", w["human"]),
        ("Resting on one reading", w["one_reading"]),
        ("Page tops, tables and the like, not checked further", w.get("not_in_book", 0)),
    ]
    out = [
        f"<h1>{e(d['title'] or 'Untitled')}</h1><p class=dim>{e(', '.join(str(x) for x in (d['author'], d['publisher'], d['year']) if x))}. "
        f"{r['pages']['images']} page images, {w['total']:,} words.</p>"
    ]
    out.append(
        f"<p class=big>{'Nothing is waiting for you.' if not todo else f'{len(todo)} thing' + ('s are' if len(todo) != 1 else ' is') + ' waiting for you to look at.'}</p>"
    )
    for f in r["flags"]:
        out.append(f"<p><b class=now>{e(f)}</b></p>")
    out.append(
        "<h2>How far to trust the words</h2><table>"
        + "".join(f"<tr><td>{x}<td class=n>{n:,}<td class=n>{pct(n, w['total'])}" for x, n in rows)
        + "</table>"
    )
    last = r["last_check"]
    if last["pages"]:
        out.append(
            f"<p>At the end, {last['pages']} finished pages were compared with their scans, and {len(last['mended'])} faults found there were "
            "mended. Each mend needed a second witness. What could not be mended is in the list below.</p>"
        )
    else:
        out.append("<p>The finished pages were <b>not</b> compared with their scans.</p>")
    if au["lines"]:
        out.append(
            f"<p>Two readers can make the same mistake, so {au['lines']} lines they agreed on ({au['words']} words) were read a third time. "
            f"<b>{au['wrong']}</b> of them had an error{f'; {au["unclear"]} could not be judged' if au['unclear'] else ''}. "
            "That is a small sample: it would catch a common fault, not a rare one.</p>"
        )
    else:
        out.append("<p>No third check was made on the words the readers agreed on.</p>")
    for x in au["found"]:
        out.append(
            f"<div class=item>Page image {x['page']}<img alt='' src='{cut(book, x['page'], x['box'], None)}'>In the book: {e(x['text'])}<br>Third reading: {e(x['again'])}</div>"
        )
    if todo:
        out.append(
            "<h2>To look at</h2><p class=dim>Riskiest first. To settle one, add the row shown to <code>corrections.tsv</code> in the book’s folder, "
            "with the right words in the last column but one, and build again. To leave it as it is, use the “accept” row.</p>"
        )
        for i in todo[:200]:
            b = ",".join(map(str, i["box"])) if i.get("box") else "-"
            where = f"Page {e(i['printed'])} (image {i['page']})" if i.get("printed") else f"Page image {i['page']}"
            text = ""
            if i.get("candidates"):
                text = (
                    f"…{e(i.get('before', ''))} <b class=now>{e(i.get('now') or '(nothing)')}</b> {e(i.get('after', ''))}…<br><small>The readings: "
                    + " / ".join(e(c or "(nothing)") for c in i["candidates"])
                    + "</small>"
                )
                row = f"{i['page']}\t{b}\ttext\t{i.get('now') or '-'}\t{i['candidates'][1] or '-'}\t"
            elif i["kind"] == "label":
                row = f"{i['page']}\t{b}\tlabel\t{i['now']}\tbody\t"
            elif i["kind"] in ("broken_paragraph", "join"):
                row = f"{i['page']}\t{b}\tjoin\t-\t-\t"
            elif i["kind"] == "last_check" and i.get("box") and i["fault"] in ("split", "join"):
                row = f"{i['page']}\t{b}\t{i['fault']}\t-\t-\t"
            elif i["kind"] == "last_check" and i.get("box") and i["fault"] in LABEL_FOR:
                row = f"{i['page']}\t{b}\tlabel\t-\t{LABEL_FOR[i['fault']]}\t"
            else:
                row = ""
            if i.get("text"):
                text += f"<br>{e(i['text'])}"
            out.append(
                f"<div class=item id=i{i['id']}><b>{where}.</b> {e(i['question'])}<img alt='' src='{cut(book, i['page'], i.get('strip'), i.get('box'))}'>{text}"
                + (f"<br><code>{e(row)}</code>" if row else "")
                + f"<br><code>-\t-\taccept\t{i['id']}\t-\t</code></div>"
            )
    out.append(
        "<h2>The book’s structure</h2><table><tr><th>Heading<th>Printed page<th>Image>".replace("Image>", "Image")
        + "".join(
            f"<tr><td style='padding-left:{(h['level'] - 1) * 1.5}rem'>{e(h['title'])}<td>{e(h['printed'])}<td>{h['page']}"
            for h in r["outline"]
        )
        + "</table>"
    )
    if r["printed_contents"]:
        out.append(
            "<details><summary>The printed table of contents, for comparison</summary><table>"
            + "".join(f"<tr><td>{e(t)}<td>{e(p)}" for t, p in r["printed_contents"])
            + "</table></details>"
        )
    out.append(
        f"<p>{r['notes']} footnotes. {len(r['joins'])} paragraphs joined across a page break. {len(r['hyphens'])} words joined across a line end.</p>"
    )
    gone = r["pages"]["left_out"]
    if gone:
        by: dict[str, list[int]] = {}
        for g in gone:
            by.setdefault(g["kind"].replace("_", " "), []).append(g["page"])
        out.append("<p>Pages left out: " + "; ".join(f"{k} ({', '.join(map(str, v))})" for k, v in by.items()) + ".</p>")
    unsure = [h for h in r["hyphens"] if h["why"].startswith(("no evidence", "the halves"))]
    for title, data in (
        ("Lines left out of the text", [(x["page"], x["label"].replace("_", " "), x["text"]) for x in r["removed"]]),
        ("Line-end hyphens decided on weak evidence", [(x["page"], x["word"], x["why"]) for x in unsure]),
        ("Paragraphs joined across pages", [(x["page"], "", x["text"]) for x in r["joins"]]),
        (
            "Words changed after looking again",
            [(x["page"], x["was"] or "(nothing)", x["now"] or "(nothing)") for x in r["changed"]],
        ),
    ):
        if data:
            out.append(
                f"<details><summary>{title} ({len(data)})</summary><table>"
                + "".join(f"<tr><td class=n>{a}<td>{e(str(b))}<td>{e(str(c))}" for a, b, c in data)
                + "</table></details>"
            )
    v = r["validation"]
    out.append(
        "<h2>File check</h2><p>"
        + (f"EPUBCheck {e(v['version'])}: {v['errors']} errors, {v['warnings']} warnings." if v["ran"] else e(v["messages"][0]))
        + "</p>"
    )
    if v["ran"] and v["messages"]:
        out.append("<ul>" + "".join(f"<li>{e(m)}" for m in v["messages"]) + "</ul>")
    eng = (
        "; ".join(f"{k} ({n} pages)" for k, n in {**r["engines"]["first"]}.items()),
        "; ".join(f"{k} ({n} pages)" for k, n in r["engines"]["second"].items()),
    )
    out.append(
        f"<h2>How it was made</h2><p>First reading: {e(eng[0])}. Second reading: {e(eng[1])}. Cost of the paid services: ${r['total_usd']:.2f}. Rebind {r['rebind']}.</p>"
    )
    return (
        f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Report: {e(d['title'] or 'Untitled')}</title>"
        f"<style>{CSS}</style>" + "\n".join(out) + "</html>"
    )
