"""Line up the two readings of a page, give every word of the first a place on the page, and find where they differ."""

from __future__ import annotations

import collections
import copy
import difflib
import statistics

from ..text import carry_italics, key, letters, parse_line


def union(boxes: list[list[int]]) -> list[int]:
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def first_lines(text: str) -> list[dict]:
    """The first reading as lines of tokens."""
    out, margin = [], False
    for raw in carry_italics(text.splitlines()):
        if raw.strip().lower() == "[margin]":
            margin = True
            continue
        if raw.strip().startswith("```") or not raw.strip():
            continue
        tokens = parse_line(raw)
        if tokens:
            out.append({"id": f"f{len(out):03d}", "tokens": tokens, **({"margin": True} if margin else {})})
    return out


LONG = 110  # no printed line has this many letters: the reader ran a whole paragraph together


def printed_lines(text: str, second: dict) -> list[dict]:
    """The first reading's lines. A paragraph it ran together is cut where the second reading steps to another line."""
    lines = first_lines(text)
    if not any(len(" ".join(t.get("t", "") for t in ln["tokens"])) > LONG for ln in lines):
        return lines
    out: list[dict] = []
    for plain_line, placed in zip(lines, align(lines, second)["lines"], strict=True):
        if len(" ".join(t.get("t", "") for t in plain_line["tokens"])) <= LONG:
            out.append(plain_line)
            continue
        parts: list[list[dict]] = [[]]
        last = None
        for t, p in zip(plain_line["tokens"], placed["tokens"], strict=True):
            box = p.get("box") if p.get("s") == "agreed" else None
            if box and last and abs((box[1] + box[3]) - (last[1] + last[3])) > 1.2 * min(box[3] - box[1], last[3] - last[1]):
                parts.append([])
            last = box or last
            parts[-1].append(t)
        out += [{**plain_line, "id": plain_line["id"] + (f"x{i}" if i else ""), "tokens": x} for i, x in enumerate(parts) if x]
    return out


def align(text: str | list[dict], second: dict) -> dict:
    """{'lines': the first reading with boxes, 'diffs': places where the readings differ, 'share': how much they agree}"""
    lines = first_lines(text) if isinstance(text, str) else copy.deepcopy(text)
    a = [(li, ti, t) for li, ln in enumerate(lines) for ti, t in enumerate(ln["tokens"]) if "t" in t and key(t["t"])]
    b = [(si, w) for si, ln in enumerate(second["lines"]) for w in ln["words"] if key(w["text"])]
    ka, kb = [key(t["t"]) for _, _, t in a], [key(w["text"]) for _, w in b]
    hit_a: list[int | None] = [None] * len(a)  # index in b that stands for this word
    hit_b: list[int | None] = [None] * len(b)

    def take(i: int, j: int) -> None:
        hit_a[i], hit_b[j] = j, i
        w = b[j][1]
        a[i][2].update(box=w["box"], line=b[j][0], s="agreed")

    ops = difflib.SequenceMatcher(None, ka, kb, autojunk=False).get_opcodes()
    for op, i1, i2, j1, _ in ops:
        if op == "equal":
            for d in range(i2 - i1):
                take(i1 + d, j1 + d)
    # text that both have in different places: notes printed side by side, margin notes, columns
    moved = False
    for smallest in (4, 2):
        ra = [i for i in range(len(a)) if hit_a[i] is None]
        rb = [j for j in range(len(b)) if hit_b[j] is None]
        if len(ra) < smallest or len(rb) < smallest:
            break
        for block in difflib.SequenceMatcher(
            None, [ka[i] for i in ra], [kb[j] for j in rb], autojunk=False
        ).get_matching_blocks():
            if block.size >= smallest and len("".join(ka[ra[block.a + d]] for d in range(block.size))) >= 8:
                moved = True
                for d in range(block.size):
                    take(ra[block.a + d], rb[block.b + d])

    diffs = []
    for op, i1, i2, j1, j2 in ops:
        if op == "equal":
            continue
        ia = [i for i in range(i1, i2) if hit_a[i] is None]
        jb = [j for j in range(j1, j2) if hit_b[j] is None]
        if not ia and not jb:
            continue
        for xa, xb in pieces(ia, jb, a, b):
            diffs.append(make_diff(xa, xb, a, b, hit_a, hit_b, second, lines))
    place(lines, second)
    agreed = sum(h is not None for h in hit_a)
    return {
        "lines": lines,
        "diffs": diffs,
        "words": len(a),
        "second_words": len(b),
        "moved": moved,
        "share": round(2 * agreed / max(1, len(a) + len(b)), 4),
    }


def pieces(ia: list[int], jb: list[int], a: list, b: list) -> list[tuple[list[int], list[int]]]:
    """A difference, cut so that each piece is one place on the page and can be shown in one strip."""
    if ia and not jb:  # words found elsewhere leave holes: what is left on each side of a hole is a place of its own
        runs: list[list[int]] = [[ia[0]]]
        for i in ia[1:]:
            if i != runs[-1][-1] + 1 or a[i][0] != a[i - 1][0]:
                runs.append([])
            runs[-1].append(i)
        return [(run, []) for run in runs]
    if len(ia) <= 4 and len(jb) <= 4:
        return [(ia, jb)]
    if ia and jb and len(ia) == len(jb):
        rows: dict[int, tuple[list[int], list[int]]] = {}
        for i, j in zip(ia, jb, strict=True):
            row = rows.setdefault(b[j][0], ([], []))
            row[0].append(i)
            row[1].append(j)
        return list(rows.values())
    if not ia:
        by_line: dict[int, list[int]] = {}
        for j in jb:
            by_line.setdefault(b[j][0], []).append(j)
        return [([], v) for v in by_line.values()]
    return [(ia, jb)]


def make_diff(ia: list[int], jb: list[int], a: list, b: list, hit_a: list, hit_b: list, second: dict, lines: list) -> dict:
    wa, wb = [a[i][2]["t"] for i in ia], [b[j][1]["text"] for j in jb]
    if jb:
        box, rows = union([b[j][1]["box"] for j in jb]), {b[j][0] for j in jb}
    else:  # nothing under it: take the place between its neighbours
        near = [hit_a[i] for i in (ia[0] - 1, ia[-1] + 1) if 0 <= i < len(a) and hit_a[i] is not None]
        rows = {b[j][0] for j in near}
        box = union([b[j][1]["box"] for j in near]) if near else None
    if box:
        for i in ia:
            a[i][2].setdefault("box", box)
            if rows:
                a[i][2].setdefault("line", min(rows))
        if len(ia) == len(jb):
            for i, j in zip(ia, jb, strict=True):
                a[i][2]["box"], a[i][2]["line"] = b[j][1]["box"], b[j][0]
    at = [[a[i][0], a[i][1]] for i in ia]
    if not at:  # where missing words would go: after the word before them
        before = [hit_b[j] for j in range(jb[0] - 1, -1, -1) if hit_b[j] is not None][:1]
        at_after = [a[before[0]][0], a[before[0]][1]] if before else [-1, -1]
    else:
        at_after = None
    what = kind(wa, wb)
    if len(ia) == 1 and len(jb) == 1:  # a raised note letter that the second reading ran into the word: Greek, Greeka
        after = lines[a[ia[0]][0]]["tokens"][a[ia[0]][1] + 1 :][:1]
        if after and "ref" in after[0] and letters(wb) == letters(wa) + letters([after[0]["ref"]]):
            what = "marker"
    return {
        "kind": what,
        "first": wa,
        "second": wb,
        "at": at,
        "after": at_after,
        "box": box,
        "rows": sorted(rows),
        "strip": union([second["lines"][r]["box"] for r in rows]) if rows else None,
        "conf": round(statistics.mean(b[j][1]["conf"] for j in jb), 3) if jb else None,
    }


def kind(a: list[str], b: list[str]) -> str:
    la, lb = letters(a), letters(b)
    if la == lb:
        return "format"
    strip = lambda s: s.rstrip("0123456789")  # noqa: E731
    if strip(la) == strip(lb) and (not la or not lb or la[-1:].isdigit() != lb[-1:].isdigit()) and len(la) + len(lb) < 60:
        if strip(la) or len(la + lb) <= 2:
            return "marker"
    if (not a or not b) and all(len(key(w)) == 1 and key(w) not in "aio" for w in a + b):
        return "speck"
    if not a:
        return "missing" if len(b) >= 4 else "word"
    if not b:
        return "unsupported" if len(a) >= 4 else "word"
    if any(c.isdigit() for c in la + lb):
        return "number"
    return "word" if len(a) <= 12 and len(b) <= 12 else "garbled"


def place(lines: list[dict], second: dict) -> None:
    """A box for each line of the first reading, from the words in it that have one, leaving strays out."""
    users = collections.Counter(r for ln in lines for r in {t.get("line") for t in ln["tokens"] if t.get("s") == "agreed"})
    for ln in lines:
        boxes = [t["box"] for t in ln["tokens"] if t.get("box") and t.get("s") == "agreed"] or [
            t["box"] for t in ln["tokens"] if t.get("box")
        ]
        if not boxes:
            ln["box"] = None
            continue
        mid = statistics.median((b[1] + b[3]) / 2 for b in boxes)
        tall = statistics.median(b[3] - b[1] for b in boxes)
        near = [b for b in boxes if abs((b[1] + b[3]) / 2 - mid) < 0.9 * tall] or boxes
        ln["box"] = union(near)
        # marks with no letters in them, such as a hanging quotation mark, belong to the line as well
        rows = {t.get("line") for t in ln["tokens"] if t.get("s") == "agreed"}
        if len(rows) == 1 and (row := rows.pop()) is not None and users[row] == 1:
            ln["box"] = union([ln["box"], second["lines"][row]["box"]])
    for i, ln in enumerate(lines):  # a line nothing matched sits between its neighbours
        if ln["box"] is None:
            up = next((x["box"] for x in reversed(lines[:i]) if x["box"]), None)
            down = next((x["box"] for x in lines[i + 1 :] if x["box"]), None)
            if up and down and down[1] > up[3]:
                ln["box"] = [min(up[0], down[0]), up[3], max(up[2], down[2]), down[1]]
            elif up or down:
                ln["box"] = list(up or down or [])
            ln["guessed"] = True
