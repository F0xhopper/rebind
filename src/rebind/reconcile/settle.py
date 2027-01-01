"""Stage 4: settle every place where the two readings differ, and audit a sample of what they agreed on."""

from __future__ import annotations

import collections
import concurrent.futures as cf
import hashlib
import re
import unicodedata

from PIL import Image
from rapidfuzz import fuzz

from ..book import Book, digest
from ..context import Context
from ..engines import claude
from ..read import NOT_READ, in_scope, is_old, offline
from ..text import _FOLD, EDGE, key, known, letters, parse_line, plain
from .align import align, printed_lines, union

HARD_SHARE = 0.85  # readings that agree on less than this send the page to the careful reader
AUDIT_LINES, AUDIT_RULED = 24, 12
VERSION = 10


def strip(book: Book, n: int, box: list[int], pad: float = 0.45) -> Image.Image:
    with Image.open(book.image(n)) as im:
        im.load()
        tall = max(20, min(box[3] - box[1], 160))
        return im.crop(
            (
                max(0, box[0] - 50),
                max(0, int(box[1] - pad * tall)),
                min(im.width, box[2] + 50),
                min(im.height, int(box[3] + pad * tall)),
            )
        )


def context(tokens: list[str], i1: int, i2: int) -> str:
    return " ".join([*tokens[max(0, i1 - 4) : i1], "[[" + (" ".join(tokens[i1:i2]) or "(nothing)") + "]]", *tokens[i2 : i2 + 4]])


def compare(text: str, readings: list[dict]) -> dict:
    """The first reading against one or two checking readings. A word that either of them saw is agreed."""
    best_reading = max(readings, key=lambda r: align(text, r)["share"]) if len(readings) > 1 else readings[0]
    lines = printed_lines(text, best_reading)
    tries = sorted((align(lines, r) for r in readings), key=lambda a: a["share"], reverse=True)
    best = tries[0]
    if len(tries) > 1:
        mine_before = {ln["id"]: {"tokens": [{"s": t.get("s")} for t in ln["tokens"]]} for ln in best["lines"]}
        seen = [[t.get("s") == "agreed" for t in ln["tokens"]] for ln in tries[1]["lines"]]
        for d in best["diffs"]:
            if d["at"] and all(seen[li][ti] for li, ti in d["at"]):
                d["backed"] = True
                for li, ti in d["at"]:
                    best["lines"][li]["tokens"][ti].update(tries[1]["lines"][li]["tokens"][ti])
            elif d["after"] and d["after"][0] >= 0 and len(d["second"]) < 4:
                # a word that only one checker has: two against one, if the other checker read the words on both sides
                li, ti = d["after"]
                row = [seen[li][i] for i in range(ti, len(seen[li])) if "t" in best["lines"][li]["tokens"][i]][:2]
                extra = {key(w) for x in tries[1]["diffs"] if not x["at"] and x["after"][0] == li for w in x["second"]}
                d["backed"] = len(row) == 2 and all(row) and not extra & {key(w) for w in d["second"]}
        best["diffs"] = [d for d in best["diffs"] if not d.get("backed")]
        for mine, other in zip(best["lines"], tries[1]["lines"], strict=True):  # each line's place from whoever read it better
            a, b = (sum(t.get("s") == "agreed" for t in ln["tokens"]) for ln in (mine_before[mine["id"]], other))
            wide = lambda ln: ln["box"][2] - ln["box"][0] if ln["box"] else 0  # noqa: E731
            if (
                other["box"]
                and not other.get("guessed")
                and (b > a or mine.get("guessed") or (b == a and wide(other) > wide(mine)))
            ):
                mine["box"] = other["box"]
                mine.pop("guessed", None)
        words = [t for ln in best["lines"] for t in ln["tokens"] if "t" in t and key(t["t"])]
        agreed = sum(t.get("s") == "agreed" for t in words)
        best["share"] = round(2 * agreed / max(1, len(words) + best["second_words"]), 4)
    return best


def first_row(reading: dict | None) -> str:
    """The letters of the line at the top of a page, without its page number."""
    rows = sorted((reading or {"lines": []})["lines"], key=lambda ln: ln["box"][1])[:1]
    return letters([w["text"] for w in rows[0]["words"] if not any(c.isdigit() for c in w["text"])]) if rows else ""


def top_row(reading: dict | None) -> str:
    """All of the line at the top of a page that has the page's number in it, or nothing."""
    rows = sorted((reading or {"lines": []})["lines"], key=lambda ln: ln["box"][1])[:1]
    words = [w["text"] for w in rows[0]["words"]] if rows else []
    return letters(words) if words and (words[0].strip(EDGE).isdigit() or words[-1].strip(EDGE).isdigit()) else ""


def is_head(d: dict, heads: list[str]) -> bool:
    """Words only the checker has that are the running head, which is left out of the book anyway."""
    said = letters([w for w in d["second"] if not any(c.isdigit() for c in w)])
    return len(said) > 5 and sum(fuzz.ratio(said, h) > 84 for h in heads) >= 4


def without_head(d: dict, tops: list[str]) -> None:
    """The judge was shown two rows, and the upper one is the running head: 'THE OUTWARD SENSES 159 favour' is 'favour'."""
    if d.get("answer") not in ("second", "neither") or not d["first"]:
        return
    words = d["second"] if d["answer"] == "second" else d["text"].split()
    for top in tops:
        for k in range(2, len(words)):
            if len(top) > 5 and letters(words[:k]) == top and not letters(d["first"]).startswith(top[:5]):
                rest = " ".join(words[k:])
                d.update(answer="neither" if d["answer"] == "neither" else "first")
                d["text"] = rest if d["answer"] == "neither" else ""
                return


def only_marks(d: dict, lines: list[dict], new: list[str]) -> bool:
    """Whether the answer differs from the text only by the numbers of notes, which stand there already as marks."""
    if not any(c.isdigit() for w in new for c in w):
        return False
    flat = [(li, ti, t) for li, ln in enumerate(lines) for ti, t in enumerate(ln["tokens"])]
    at = {(li, ti): i for i, (li, ti, _) in enumerate(flat)}
    if d["at"]:
        i, j = at[tuple(d["at"][0])], at[tuple(d["at"][-1])] + 1
    elif d["after"] and tuple(d["after"]) in at:
        i = j = at[tuple(d["after"])] + 1
        if j < len(flat) and flat[j][0] == d["after"][0]:  # inside a line a number may have been taken for a mark
            return False
    else:
        return False
    first = i - 1 if i and "ref" in flat[i - 1][2] else i
    last = j + 1 if j < len(flat) and "ref" in flat[j][2] else j
    said = letters(new)
    return any(
        any("ref" in t for _, _, t in flat[a:b]) and letters([t.get("ref") or t["t"] for _, _, t in flat[a:b]]) == said
        for a in {first, i}
        for b in {last, j}
    )


def long_gap(d: dict) -> bool:
    """A passage that only one side has: reason enough to read the whole page again with the dearer model.

    Shorter gaps are put to the judge, which costs a tenth as much. Of 73 pages read again in a worn book, 61 came out the same.
    """
    if d["kind"] == "missing":
        words = [key(w) for w in d["second"]]
        return sum(len(w) > 1 and known(w) for w in words) >= max(8, 0.6 * len(words))
    return d["kind"] in ("unsupported", "garbled") and len(d["first"]) >= 12


def not_in_book(book: Book, aligned: dict[int, dict]) -> set[tuple[int, int]]:
    """(page, line) of every line whose words the ebook leaves out or shows as a picture."""
    from ..structure.label import NO_TEXT, sort_lines

    pages = sort_lines(book, {n: {"n": n, "lines": r["lines"]} for n, r in aligned.items()}).pages
    return {(n, i) for n, lines in pages.items() for i, ln in enumerate(lines) if ln.label in NO_TEXT}


def settle(book: Book, ctx: Context) -> None:
    pages = [p["n"] for p in in_scope(book) if p["kind"] not in NOT_READ]
    kinds = {p["n"]: p["kind"] for p in in_scope(book)}
    old, off = is_old(book), offline(book)
    aligned: dict[int, dict] = {}

    def line_up(n: int) -> tuple[int, dict]:
        first, second = book.reading("first", n), book.reading("second", n)
        assert first and second
        readings = [x for x in (second, book.reading("third", n)) if x]
        best = compare(first["text"], readings)
        best["reader"] = first["model"] or first["engine"]
        hard = (
            kinds[n] in ("text", "index")
            and best["second_words"] > 30
            and (best["share"] < HARD_SHARE or any(long_gap(d) for d in best["diffs"]))
        )
        if hard and first["engine"] == "claude" and first["model"] != claude.SONNET and not off:
            k = digest("careful", first["key"])
            again = book.reading("careful", n)
            if (not again or again.get("key") != k) and ctx.free:
                return n, best
            if not again or again.get("key") != k:
                r = claude.read_page(ctx, book.image(n), n, old=old, careful=True)
                again = {"engine": "claude", "model": r.model, "text": r.text if r.whole else "", "key": k}
                book.save_reading("careful", n, again)
            if again["text"]:
                other = compare(again["text"], readings)
                if other["share"] >= best["share"] - 0.01:
                    best = {**other, "reader": again["model"]}
        return n, best

    with cf.ThreadPoolExecutor(8) as pool:
        for i, (n, r) in enumerate(pool.map(line_up, pages)):
            ctx.check_cancelled()
            aligned[n] = r
            ctx.progress("compare", i + 1, len(pages))

    # words both readings found somewhere in this book: the book's own word list
    vocab: collections.Counter[str] = collections.Counter()
    for r in aligned.values():
        vocab.update(key(t["t"]) for ln in r["lines"] for t in ln["tokens"] if t.get("s") == "agreed")

    parts: collections.Counter[str] = collections.Counter()
    for r in aligned.values():
        parts.update(x for ln in r["lines"] for t in ln["tokens"] if t.get("s") == "agreed" for x in runs(t["t"]))
    witnesses(book, aligned)

    unused = not_in_book(book, aligned)
    heads = [top for n in pages if (top := first_row(book.reading("second", n)))]
    jobs = []
    for n, r in aligned.items():
        for d in r["diffs"]:
            d["id"] = hashlib.sha1(f"{n}|{d['box']}|{d['first']}|{d['second']}".encode()).hexdigest()[:10]
            d["how"] = "marker" if note_number(d, r["lines"]) else rule(d, vocab, old)
            if d["kind"] == "missing" and is_head(d, heads):
                d["how"] = "head"
            if d["how"] == "ask" and same_place(d, r["lines"]):
                d["how"] = "moved"
            on = {li for li, _ in d["at"]} or ({d["after"][0]} if d["after"] and d["kind"] != "missing" else set())
            if d["how"] in ("ask", "rule") and on and all((n, li) in unused for li in on):
                d["how"] = "unused"
            if d["how"] == "rule" and int(d["id"], 16) % 10 == 0:
                d["audit"] = True
            if d["how"] == "ask" or d.get("audit"):
                jobs.append((n, r, d))
    ruled = [j for j in jobs if j[2].get("audit")]
    for _, _, d in ruled[AUDIT_RULED:]:
        d.pop("audit")
    jobs = [j for j in jobs if j[2]["how"] == "ask" or j[2].get("audit")]

    saved = {x["id"]: x for n in pages for x in book.read_json("decisions", f"{n:04d}.json", default=[])}

    def decide(job) -> None:
        n, r, d = job
        if d["id"] not in saved and ctx.free and d.pop("audit", None):  # the rule's own answer stands, unaudited
            return
        if d["id"] in saved:
            d.update(answer=saved[d["id"]]["answer"], text=saved[d["id"]]["text"])
            return
        if off or ctx.free or not d["strip"]:
            if d.get("witness") in ("first", "second"):  # a second Claude reading of the whole page, paid for and on disk
                d.update(answer=d["witness"], text="", by="witness")
                return
            d.update(answer="none", text="", unasked=True)
            return
        ctx.check_cancelled()
        flat = [(li, ti, t["t"]) for li, ln in enumerate(r["lines"]) for ti, t in enumerate(ln["tokens"]) if "t" in t]
        words = [w for _, _, w in flat]
        where = {(li, ti): i for i, (li, ti, _) in enumerate(flat)}
        if d["at"]:
            i1, i2 = where[tuple(d["at"][0])], where[tuple(d["at"][-1])] + 1
        else:
            i1 = i2 = where.get(tuple(d["after"]), -1) + 1
        a, b = (
            context(words, i1, i2),
            " ".join([*words[max(0, i1 - 4) : i1], "[[" + (" ".join(d["second"]) or "(nothing)") + "]]", *words[i2 : i2 + 4]]),
        )
        swap = int(d["id"], 16) % 2 == 1
        choice, said = claude.settle(ctx, strip(book, n, d["strip"]), b if swap else a, a if swap else b, n)
        if choice in "AB":
            choice = "first" if (choice == "A") != swap else "second"
        d.update(answer={"N": "neither", "?": "none"}.get(choice, choice), text=said)

    book.path("decisions").mkdir(exist_ok=True)
    finished: collections.defaultdict[int, list] = collections.defaultdict(list)
    need = collections.Counter(n for n, _, _ in jobs)
    with cf.ThreadPoolExecutor(8) as pool:
        futures = {pool.submit(decide, j): j for j in jobs}
        try:
            for i, f in enumerate(cf.as_completed(futures)):
                n, _, d = futures[f]
                f.result()
                if ctx.free and d["id"] not in saved:  # not asked yet: a later run may still pay to ask
                    continue
                finished[n].append({k: d[k] for k in ("id", "answer", "text")})
                if d["id"] not in saved or len(finished[n]) == need[n]:
                    keep = {x["id"]: x for x in book.read_json("decisions", f"{n:04d}.json", default=[]) + finished[n]}
                    book.write_json(list(keep.values()), "decisions", f"{n:04d}.json")
                ctx.progress("settle", i + 1, len(jobs))
        except BaseException:
            pool.shutdown(wait=True, cancel_futures=True)
            raise

    for n, r in aligned.items():
        tops = [top_row(book.reading(k, n)) for k in ("second", "third")]
        for d in r["diffs"]:
            without_head(d, tops)
            if d.get("answer") == "neither" and not plausible(d):
                d.update(answer="none", text="")
            if deletes(d):
                d.update(answer="first", kept=True)
            printed = len(d["first"]) == len(d["second"]) == 1 and spelling(key(d["first"][0]), key(d["second"][0]))
            if d.get("answer") == "second" and printed and not old:
                continue  # the judge and the checker both read the older spelling
            if seen := worn(d, vocab, parts, old) or ("" if old else damage(d, r["lines"], parts)):
                d.update(worn=seen, answer="first", text="")
            elif (
                d.get("answer") == "second" and d.get("witness") == "first" and d.get("by") != "witness" and not mended(d, parts)
            ):
                # the judge took the checker's word, a careful reading of the page has the first reader's: a person decides
                d.update(worn=" ".join(d["second"]), answer="first", text="", split=True)
        apply(r, old)
    audit(book, ctx, aligned, off)
    for n, r in aligned.items():
        book.write_json(
            {
                "n": n,
                "kind": kinds[n],
                "reader": r["reader"],
                "share": r["share"],
                "words": r["words"],
                "second_words": r["second_words"],
                "lines": r["lines"],
                "diffs": r["diffs"],
            },
            "text",
            f"{n:04d}.json",
        )


def rule(d: dict, vocab: collections.Counter, old: bool) -> str:
    """How a difference is handled before anyone is asked: 'format', 'marker', 'speck', 'rule', 'ask' or 'review'."""
    if d["kind"] in ("format", "marker", "speck"):
        return d["kind"]
    if d["kind"] == "garbled":
        return "review"
    a, b = [key(w) for w in d["first"]], [key(w) for w in d["second"]]
    if len(a) == len(b) == 1 and a[0].isalpha():
        # a real word against a string that is no word. When this was still asked, the real word was right 88 times out of 88.
        real, other = (known(x) or vocab[x] > 1 for x in (a[0], b[0]))
        if old and len(a[0]) > 2 and real != other and a[0].replace("f", "s") == b[0].replace("f", "s"):
            d["answer"], d["text"] = ("first" if real else "second"), ""  # an f for a long s, in either reading
            d["ruled"] = d["answer"]
            return "rule"
        name = d["first"][0].strip("\"'“‘([")[:1].isupper()  # Hammer and Hanmer: a name can be right and in no word list
        if not name and no_word(a[0], b[0], vocab) and not spelling(a[0], b[0]):
            return "rule"
    return "ask"


def plausible(d: dict) -> bool:
    """Whether a third reading can be what is printed at the place: not a remark about the picture, a scrap of it or a whole line."""
    said, sides = d["text"], [x for x in (d["first"], d["second"]) if x]
    if re.search(r"(?i)\b(strip|transcription|illegible|unreadable|unclear|marked place)\b", said) or key(said) == "nothing":
        return False
    if len(said.split()) > max(len(x) for x in sides) + 2:
        return False
    return len(letters([said])) >= 0.6 * max(len(letters(x)) for x in (d["first"] or d["second"], min(sides, key=len)))


ALIKE = [set(x) for x in ("ceo", "hnbu", "ilt1", "ftr", "nru", "vy", "ao", "gq")]  # letters that worn type turns into one another


def spelling(a: str, b: str) -> bool:
    """b is a as an older or freer hand spells it, and not a in worn type: undefilèd, surprized, antient, recieve, waggon."""
    if a == b or not a.isalpha() or not b.isalpha() or abs(len(a) - len(b)) > 1:
        return False
    if re.sub("[èé]d$", "ed", b) == a:
        return True
    habits = (
        lambda w: w.replace("z", "s"),
        lambda w: re.sub("t(?=i[aeo])", "c", w),
        lambda w: w.replace("ei", "ie"),
        lambda w: re.sub(r"(.)\1", r"\1", w),
    )
    return any(h(a) == h(b) for h in habits)


def damage(d: dict, lines: list[dict], parts: collections.Counter) -> str:
    """What the judge read, where it would turn good words into broken ones: 'communi-eating', 'tho Brit:sh', 'or' for 'for'."""
    if d.get("answer") not in ("second", "neither") or not d["first"] or d.get("witness") == "second" or not d["at"]:
        return ""
    new = d["second"] if d["answer"] == "second" else d["text"].split()
    if len(new) != len(d["first"]):
        return ""
    good = lambda w: bool(w) and w.isalpha() and (known(w) or parts[w] > 1)  # noqa: E731
    for (li, ti), x, y in zip(d["at"], d["first"], new, strict=True):
        a, b = key(x), key(y)
        if a == b or spelling(a, b):
            continue
        before = lines[li]["tokens"][ti - 1] if ti else (lines[li - 1]["tokens"] or [{}])[-1] if li else {}
        if before.get("t", "").endswith("-"):  # the second half of a word broken at the end of a line
            a, b = key(before["t"]) + a, key(before["t"]) + b
        elif x.endswith("-") or y.endswith("-"):
            return ""
        if good(a) and not good(b) or good(a) and len(a) == len(b) + 1 >= 3 and (a[1:] == b or a[:-1] == b):
            return " ".join(new)
    return ""


def no_word(a: str, b: str, vocab: collections.Counter) -> bool:
    """b is a damaged likeness of the real word a. Short strings are in every word list, so there this book's own words decide."""
    if min(len(a), len(b)) <= 3:
        return len(a) > 1 and vocab[a] >= 20 and vocab[a] > 50 * vocab[b] and abs(len(a) - len(b)) < 2 and fuzz.ratio(a, b) >= 50
    if len(b) > len(a):  # wear takes strokes away; a letter too many may be the printer's own misprint, so someone must look
        return False
    return (known(a) or vocab[a] > 1) and not known(b) and vocab[b] <= 1 and fuzz.ratio(a, b) >= 60


def runs(word: str) -> list[str]:
    """The runs of letters in a word or phrase, folded as key() folds them: '1911—Dec.,' gives ['dec']."""
    return re.findall(r"[^\W\d_]+", unicodedata.normalize("NFKC", word.translate(_FOLD)).lower())


def unlike_the_book(x: str, y: str, parts: collections.Counter) -> bool:
    """x is a word this book uses and y one it never or all but never uses, a letter away: y is x in worn type."""
    if x == y or abs(len(x) - len(y)) > 1:
        return False
    if min(len(x), len(y)) <= 3:
        return parts[x] >= 10 and not parts[y] and fuzz.ratio(x, y) >= 50
    return parts[x] >= 3 and 20 * parts[y] <= parts[x] and fuzz.ratio(x, y) >= 60


def dots_for_letter(x: str, y: str) -> bool:
    """y shows a dot, colon or dash where x has a letter or figure and is otherwise the same: a broken piece of type."""
    x, y = (w.strip('“”‘’"()[]').lower() for w in (x, y))
    if len(x) != len(y) or x == y:
        return False
    odd = [(i, a, b) for i, (a, b) in enumerate(zip(x, y, strict=True)) if a != b]
    # a stop or comma that ends the word is punctuation, and a hyphen is a hyphen: neither is a broken letter
    return all(a.isalnum() and (b in ":;_·" or (b in ".,'’" and i < len(y) - 1)) for i, a, b in odd)


def lost_figure(a: list[str], b: list[str]) -> bool:
    """The answer has the same letters and fewer figures, in the same order: wear takes a figure away, it does not add one."""
    da, db = ("".join(c for c in "".join(x) if c.isdigit()) for x in (a, b))
    it = iter(da)
    return 0 < len(db) < len(da) and all(c in it for c in db) and runs(" ".join(a)) == runs(" ".join(b))


def mended(d: dict, parts: collections.Counter) -> bool:
    """The judge's words are all words, and the first reader's are not: 'minister' for 'min'ster'. The judge mended a broken letter."""
    good = lambda w: bool(parts[w]) or known(w)  # noqa: E731
    a, b = runs(" ".join(d["first"])), runs(" ".join(d["second"]))
    return bool(a) and bool(b) and all(good(w) for w in b) and not all(good(w) for w in a)


def worn_words(a: list[str], b: list[str], parts: collections.Counter, old: bool = False) -> bool:
    """Every word the answer changes is a worn likeness of the first reader's word, by this book's own vocabulary."""
    if lost_figure(a, b):
        return True
    if len(a) != len(b):
        return False
    changed = 0
    for x, y in zip(a, b, strict=True):
        if key(x) == key(y):
            continue
        rx, ry = runs(x), runs(y)
        if old and [w.replace("f", "s") for w in rx] == [w.replace("f", "s") for w in ry]:
            return False  # in old print the first reader takes a long s for an f, and the checker is the one to believe
        alike = (
            len(rx) == len(ry) and rx != ry and all(p == q or unlike_the_book(p, q, parts) for p, q in zip(rx, ry, strict=True))
        )
        if not (alike or dots_for_letter(x, y)):
            return False
        changed += 1
    return changed > 0


def worn(d: dict, vocab: collections.Counter, parts: collections.Counter | None = None, old: bool = False) -> str:
    """What the judge read, when it is a broken-letter likeness of a real word: 'mcors' for 'moors'. The word is kept and listed."""
    if d.get("answer") not in ("second", "neither") or not d["first"]:
        return ""
    said = " ".join(d["second"]) if d["answer"] == "second" else d["text"]
    if parts is not None and worn_words(d["first"], said.split(), parts, old):
        return said
    if old or len(d["first"]) != 1:  # a word list knows nothing of old spelling: there only this book's own words count
        return ""
    a, b = key(d["first"][0]), key(said.replace(" ", ""))
    if not a.isalpha() or not b or a == b:
        return ""
    bits = [key(w) for w in said.split()]
    if (
        len(bits) > 1 and (not all(known(w) for w in bits) or len(b) == len(a) - 1) and fuzz.ratio(a, b) >= 60
    ):  # a letter worn away to nothing: me ting
        return said
    if known(a) and not known(b) and not vocab[b] and fuzz.ratio(a, b) >= 80:  # worn, or the printer's own slip: a person decides
        return said
    # two words, both real, where the one this book never uses differs only by letters that wear into one another: houses, nouses
    faint = (
        len(a) == len(b)
        and vocab[a] >= 3
        and not vocab[b]
        and all(x == y or any({x, y} <= group for group in ALIKE) for x, y in zip(a, b, strict=True))
    )
    return said if faint or no_word(a, b, vocab) else ""


def same_place(d: dict, lines: list[dict]) -> bool:
    """Words only the checker lists, that the first reading has as well: the checker put the line in another order."""
    said = letters(d["second"])
    if d["first"] or not said:
        return False
    if d["box"]:
        x0, y0, x1, y1 = d["box"]
        inside = [
            t["t"]
            for ln in lines
            for t in ln["tokens"]
            if (b := t.get("box")) and "t" in t and x0 - 4 <= (b[0] + b[2]) / 2 <= x1 + 4 and y0 <= (b[1] + b[3]) / 2 <= y1
        ]
        if inside and fuzz.ratio(said, letters(inside)) >= 80:
            return True
    unplaced = [letters([t["t"] for t in ln["tokens"] if "t" in t and t.get("s") != "agreed"]) for ln in lines]
    if len(said) >= 4 and any(said in x for x in unplaced):
        return True
    li = d["after"][0] if d["after"] else -1
    near = {key(t["t"]) for ln in lines[max(0, li - 2) : li + 3] for t in ln["tokens"] if "t" in t and t.get("s") != "agreed"}
    row = d["box"]
    for ln in lines if row else []:  # the same row, in the next column
        has = {key(t["t"]) for t in ln["tokens"] if "t" in t}
        if (
            len(d["second"]) > 1
            and ln["box"]
            and ln["box"][1] < row[3]
            and row[1] < ln["box"][3]
            and {key(w) for w in d["second"]} <= has
        ):
            return True
    telling = [key(w) for w in d["second"] if len(key(w)) > 3]
    return li >= 0 and bool(telling) and all(w in near for w in telling)


def deletes(d: dict) -> bool:
    """Whether the answer would take printed words out. The judge may change a word, never remove one: a person decides that."""
    return bool(d["first"]) and d.get("answer") == "second" and len(letters(d["second"])) < 0.6 * len(letters(d["first"]))


def same_edges(old_word: str, new_word: str) -> str:
    """The judge was told to ignore punctuation, so the first reading's stays, curly quotes and long dashes included."""
    marks = EDGE + "“”‘’—–"
    if "[?]" in old_word and "?" not in new_word:
        old_word = old_word.replace("[?]", "")
    bare = old_word.strip(marks)
    if not bare:
        return new_word
    at = old_word.index(bare)
    return old_word[:at] + new_word.strip(marks) + old_word[at + len(bare) :]


def apply(r: dict, old: bool) -> None:
    """Carry the decisions into the lines. Every changed or doubtful word remembers why."""
    inserts = []
    for d in r["diffs"]:
        tokens = [r["lines"][li]["tokens"][ti] for li, ti in d["at"]]
        how, answer = d["how"], d.get("answer")
        for t in tokens:
            t["s"] = how if how in ("format", "marker", "rule", "unused") else "single"
            t["d"] = d["id"]
        if (
            how == "format"
            and len(tokens) == 1
            and len(d["second"]) == 2
            and len(d["rows"]) == 2
            and d["second"][0].endswith("-")
        ):
            # the checker saw the word broken at the end of a line; the reader ran the lines together and kept the hyphen
            word, head = tokens[0]["t"], letters([d["second"][0]])
            at = next((i for i, c in enumerate(word) if c == "-" and letters([word[:i]]) == head), None)
            if at is not None and letters([word[at + 1 :]]):
                tokens[0]["brk"] = at + 1
        if answer in ("second", "neither"):
            new = [w for w in (d["second"] if answer == "second" else [x["t"] for x in parse_line(d["text"]) if "t" in x]) if w]
            d["was"] = d["first"]
            if only_marks(d, r["lines"], new):
                d["dup"] = True
                for t in tokens:
                    t["s"] = "settled"
                d["used"] = " ".join(t["t"] for t in tokens if t["t"])
                continue
            mark_only = bool(tokens) and not letters(
                [t["t"] for t in tokens]
            )  # a ditto mark or a dash, which the judge was told to ignore
            if (
                (not tokens or mark_only)
                and new
                and not any(c.isdigit() for w in new for c in w)
                and already_there(r, d, new, tokens)
            ):
                d["dup"] = True  # the words stand close by already: nothing is added, and the place is listed
                for t in tokens:
                    t["s"] = "settled"
                d["used"] = " ".join(t["t"] for t in tokens if t["t"])
                continue
            if mark_only and new:
                d["after"] = d["at"][-1]
                inserts.append((d, new))
                for t in tokens:
                    t["s"] = "settled"
                continue
            if tokens:
                if len(new) == len(tokens):
                    for t, w in zip(tokens, new, strict=True):
                        t["t"] = same_edges(t["t"], w)
                elif new:
                    tokens[0]["t"] = same_edges(tokens[0]["t"], " ".join(new)) if len(tokens) == 1 else " ".join(new)
                    for t in tokens[1:]:
                        t["t"] = ""
                else:
                    for t in tokens:
                        t["t"] = ""
            elif new and elsewhere(r["lines"], d):
                d["dup"] = True  # printed in another part of the page: a caption, or lettering in a picture
                d["used"] = ""
                continue
            elif new:
                inserts.append((d, new))
            for t in tokens:
                t["s"] = "settled"
        elif answer == "first":
            for t in tokens:
                t["s"] = "settled"
        d["used"] = " ".join(t["t"] for t in tokens if t["t"])
    for d, new in sorted(inserts, key=lambda x: x[0]["after"], reverse=True):
        li, ti = d["after"]
        token = [{"t": w, "i": False, "box": d["box"], "s": "settled", "d": d["id"]} for w in new]
        wrong = r["lines"][li]["tokens"][ti + 1 : ti + 3] if li >= 0 else []
        if len(new) == 1 and re.fullmatch(r"\d{2,}\W?", new[0]) and any(len(t.get("ref", "")) == len(key(new[0])) for t in wrong):
            # the first reader took a number in the text for the mark of a note
            k = next(k for k, t in enumerate(wrong) if "ref" in t)
            del r["lines"][li]["tokens"][ti + 1 : ti + 2 + k]
        if d["kind"] == "missing" and d["strip"]:
            r["lines"].insert(li + 1, {"id": f"x{d['id']}", "tokens": token, "box": d["strip"]})
        elif li >= 0:
            r["lines"][li]["tokens"][ti + 1 : ti + 1] = token
        d["used"] = " ".join(new)
    for ln in r["lines"]:
        ln["tokens"] = [t for t in ln["tokens"] if "ref" in t or t["t"]]
    r["lines"] = one_row([ln for ln in r["lines"] if ln["tokens"]])


def one_row(lines: list[dict]) -> list[dict]:
    """Pieces of one printed row that the first reader gave as two lines, the right-hand piece first: put back from left to right."""
    out: list[dict] = []
    for ln in lines:
        up = out[-1] if out else None
        if up and up.get("box") and ln.get("box") and not ln.get("guessed") and not up.get("guessed"):
            a, b = up["box"], ln["box"]
            level = min(a[3], b[3]) - max(a[1], b[1]) > 0.6 * min(a[3] - a[1], b[3] - b[1])
            upright = all(x[2] - x[0] > 0.8 * (x[3] - x[1]) for x in (a, b))
            inside = ln["id"][0] == "x" and a[0] <= b[0] and b[2] <= a[2]
            rows = {t["line"] for x in (up, ln) for t in x["tokens"] if t.get("line") is not None}
            if level and upright and len(rows) == 1 and (inside or b[2] <= a[0]):
                keyed, x = [], min(a[0], b[0])
                for t in [*up["tokens"], *ln["tokens"]]:
                    x = t["box"][0] if t.get("box") else x
                    keyed.append((x, t))
                up["tokens"] = [t for _, t in sorted(keyed, key=lambda k: k[0])]
                up["box"] = union([a, b])
                continue
        out.append(ln)
    return out


def note_number(d: dict, lines: list[dict]) -> bool:
    """Whether the checker only adds the number of a footnote that the first reader has as a mark: the mark before the word
    ('4"The'), or the one that opens the next line ('10-13. 33')."""
    if not d["first"] or not d["second"] or not d["at"]:
        return False
    (a, i), (b, j) = d["at"][0], d["at"][-1]
    before = lines[a]["tokens"][i - 1].get("ref", "") if i else ""
    rest = lines[b]["tokens"][j + 1 :]
    after = (rest or (lines[b + 1]["tokens"] if b + 1 < len(lines) else [{}]) or [{}])[0].get("ref", "")
    first, second = letters(d["first"]), letters(d["second"]).replace("\ufffe", "")
    near = lambda x, y: key(x).replace("i", "1") == key(y).replace("i", "1")  # noqa: E731
    return bool(before.isdigit() and near(second, before + first)) or bool(after.isdigit() and near(second, first + after))


def elsewhere(lines: list[dict], d: dict) -> bool:
    """Whether words only the checker saw stand nowhere near the place in the text they would be put into."""
    li, box = d["after"][0], d.get("box")
    near = [ln["box"] for ln in lines[max(0, li) : li + 2] if ln.get("box")]
    if d["kind"] == "missing" or not box or not near:
        return False
    return all(box[1] > b[3] + (b[3] - b[1]) or box[3] < b[1] - (b[3] - b[1]) for b in near)


def already_there(r: dict, d: dict, new: list[str], tokens: list[dict]) -> bool:
    """Whether words the judge would add stand in the line already, or open the next one: 'Man-' before 'Manchester'."""
    li = d["at"][0][0] if d["at"] else (d["after"] or [-1])[0]
    if li < 0:
        return False
    mine = {id(t) for t in tokens}
    pool = [t["t"] for t in r["lines"][li]["tokens"] if "t" in t and id(t) not in mine]
    if li + 1 < len(r["lines"]):
        pool += [t["t"] for t in r["lines"][li + 1]["tokens"] if "t" in t][:6]
    have = [letters([p]) for p in pool]
    telling = [w for w in new if len(letters([w])) >= 2]
    return bool(telling) and all(
        any(fuzz.ratio(k, h) >= 75 or (w.endswith("-") and len(k) >= 3 and h.startswith(k)) for h in have)
        for w in telling
        for k in [letters([w])]
    )


def around(
    mine: list[str], other: list[str], theirs: list[str], starts: dict[tuple, list[int]], i1: int, i2: int
) -> list[str] | None:
    """The careful reading's words at a place, found by the words on both sides of it. None if they are not found just once."""
    before, after = mine[max(0, i1 - 3) : i1], mine[i2 : i2 + 3]
    if len(before) < 2 or len(after) < 2:
        return None
    hits = []
    for j in starts.get(tuple(before), []):
        for gap in range(8):
            k = j + len(before) + gap
            if theirs[k : k + len(after)] == after:
                hits.append(other[j + len(before) : k])
                break
    return hits[0] if len(hits) == 1 else None


def witnesses(book: Book, aligned: dict[int, dict]) -> None:
    """What a careful reading of the page, paid for but not used as the text, has at each difference and at each agreed word."""
    for n, r in aligned.items():
        again = book.reading("careful", n)
        if not again or not again.get("text") or r["reader"] == again.get("model"):
            continue
        flat = [(li, ti, t) for li, ln in enumerate(r["lines"]) for ti, t in enumerate(ln["tokens"]) if "t" in t and key(t["t"])]
        where = {(li, ti): i for i, (li, ti, _) in enumerate(flat)}
        mine = [key(t["t"]) for _, _, t in flat]
        other = [w for raw in again["text"].splitlines() for x in parse_line(raw) if "t" in x and key(w := x["t"])]
        theirs = [key(w) for w in other]

        starts: collections.defaultdict[tuple, list[int]] = collections.defaultdict(list)
        for size in (2, 3):
            for j in range(len(theirs) - size + 1):
                starts[tuple(theirs[j : j + size])].append(j)

        for d in r["diffs"]:
            if d["at"]:
                at = [where[tuple(x)] for x in d["at"] if tuple(x) in where]
                if not at:
                    continue
                said = around(mine, other, theirs, starts, at[0], at[-1] + 1)
            elif d["after"] and tuple(d["after"]) in where:
                i = where[tuple(d["after"])] + 1
                said = around(mine, other, theirs, starts, i, i)
            else:
                said = None
            if said is not None:
                d["witness"] = (
                    "first"
                    if letters(said) == letters(d["first"])
                    else "second"
                    if d["second"] and letters(said) == letters(d["second"])
                    else "other"
                )
        r["doubts"] = []
        for i, (li, ti, t) in enumerate(flat):
            if t.get("s") != "agreed":
                continue
            said = around(mine, other, theirs, starts, i, i + 1)
            if said is None and i + 1 < len(flat) and flat[i + 1][2].get("s") == "agreed":  # a word both readers broke in two
                pair = around(mine, other, theirs, starts, i, i + 2)
                if pair is not None and len(pair) == 1 and letters(pair) != letters([t["t"], flat[i + 1][2]["t"]]):
                    said = pair
                else:
                    continue
            if said is not None and len(said) <= 2 and letters(said) != letters([t["t"]]):
                r["doubts"].append({"at": [li, ti], "box": t.get("box"), "word": t["t"], "careful": " ".join(said)})
                t["w"] = " ".join(said)  # carried on the word, so that the report finds it after the lines are rebuilt


def audit(book: Book, ctx: Context, aligned: dict[int, dict], off: bool) -> None:
    """Agreement is strong evidence, not proof. Read a random sample of agreed lines again and count what was wrong."""
    lines = [
        (n, ln)
        for n, r in aligned.items()
        for ln in r["lines"]
        if len(ln["tokens"]) >= 5 and ln["box"] and all(t.get("s") == "agreed" for t in ln["tokens"] if "t" in t)
    ]
    lines.sort(key=lambda x: hashlib.sha1(f"{x[0]}|{plain(x[1]['tokens'])}".encode()).hexdigest())
    lines = lines[:AUDIT_LINES] if not off else []
    saved = {x["id"]: x for x in book.read_json("decisions", "audit.json", default=[])}

    def one(job):
        n, ln = job
        text = plain(ln["tokens"])
        ident = digest(n, text, ln["box"])
        if ident not in saved and ctx.free:
            return None
        if ident not in saved:
            saved[ident] = {
                "id": ident,
                "page": n,
                "box": ln["box"],
                "text": text,
                "again": claude.read_strip(ctx, strip(book, n, ln["box"], 0.15), n),
            }
        out = saved[ident]
        mine, again = (
            [key(w) for w in text.split() if key(w)],
            [key(w) for w in plain(parse_line(out["again"])).split() if key(w)],
        )
        same = letters(mine) == letters(again) or letters(mine) in letters(again)
        if not same and "answer" not in out and out["again"] and not ctx.free:
            a, b = text, plain(parse_line(out["again"]))
            choice, said = claude.settle(ctx, strip(book, n, ln["box"]), f"[[{a}]]", f"[[{b}]]", n)
            out["answer"], out["said"] = choice, said
        out["wrong"] = not same and out.get("answer") in ("B", "N")
        out["unclear"] = not out["again"] or out.get("answer") == "?"
        return out

    with cf.ThreadPoolExecutor(8) as pool:
        rows = [r for r in pool.map(one, lines) if r]
    book.write_json(rows, "decisions", "audit.json")
    ctx.progress("audit", len(rows), max(1, len(rows)))


__all__ = ["settle", "strip", "union"]
