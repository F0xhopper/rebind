"""Load several readings of the same page image as word lists, and align them."""
import json, re, unicodedata, difflib, html, glob, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('PILOT_DATA', os.path.join(HERE, 'data'))   # page images and engine outputs; not in git
TRUTH = os.path.join(HERE, 'truth')
TRUTH_LEAVES = [60, 100, 141, 144]
TAG = re.compile(r'<[^>]+>')

def enter_data():
    """All scripts read engine outputs by relative path from the data directory."""
    os.chdir(DATA)

def truth_lines(n):
    """Hand-checked text of one page, one printed line per line, running header left out."""
    with open(os.path.join(TRUTH, f'leaf{n:04d}.txt'), encoding='utf-8') as f:
        return [l.rstrip('\n') for l in f if l.strip()]

def join_lines(lines):
    """Join text lines into one word list, rejoining words hyphenated at a line end."""
    words = []
    carry = None
    for ln in lines:
        toks = ln.split()
        if not toks:
            continue
        if carry is not None:
            toks[0] = carry + toks[0]
            carry = None
        if len(toks[-1]) > 1 and toks[-1].endswith('-') and toks[-1][-2].isalpha():
            carry = toks.pop()[:-1]
        words.extend(toks)
    if carry is not None:
        words.append(carry + '-')
    return words

def abbyy_lines(page):
    # hOCR order is ABBYY's own reading order
    return [l['t'] for l in page['lines']]

def vision_lines(page, sort=True):
    ls = page['lines']
    if sort:
        # group into rows by vertical centre, then left to right
        ls = sorted(ls, key=lambda l: ((l['b'][1] + l['b'][3]) / 2, l['b'][0]))
        rows, out = [], []
        for l in ls:
            cy = (l['b'][1] + l['b'][3]) / 2
            if rows and abs(cy - rows[-1][0]) < 0.6 * (l['b'][3] - l['b'][1]):
                rows[-1][1].append(l)
            else:
                rows.append([cy, [l]])
        for _, r in rows:
            out.extend(sorted(r, key=lambda l: l['b'][0]))
        ls = out
    return [l['t'] for l in ls]

def box_lines(path):
    """Lines of a Tesseract or Kraken reading (JSON written by tesseract_ocr.py / kraken_ocr.py), top to bottom."""
    page = json.load(open(path, encoding='utf-8'))
    out = []
    for t in vision_lines(page):
        t = unicodedata.normalize('NFC', t)          # CATMuS models write decomposed accents
        if t.endswith('\u00ac'): t = t[:-1] + '-'     # and mark a line-end word break with a not sign
        out.append(t)
    return out

def marker_blocks(path):
    d = json.load(open(path))
    out = []
    def walk(b):
        ch = b.get('children')
        if ch:
            for c in ch: walk(c)
        elif b.get('block_type') not in ('Page', 'Document'):
            h = b.get('html') or ''
            h = re.sub(r'<br\s*/?>', '\n', h)
            h = re.sub(r'</(p|h\d|li|tr|div)>', '\n', h)
            t = html.unescape(TAG.sub('', h))
            out.append({'type': b['block_type'], 'bbox': b.get('bbox'), 'text': t})
    walk(d)
    return out

def marker_words(path):
    words = []
    for b in marker_blocks(path):
        words.extend(join_lines(b['text'].split('\n')))
    return words

def key(tok):
    """Comparison key: fold quotes/dashes/ligatures, drop surrounding punctuation, lowercase."""
    t = unicodedata.normalize('NFKC', tok)
    t = t.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"').replace('—', '-').replace('–', '-')
    t = t.replace('æ', 'ae').replace('œ', 'oe').replace('Æ', 'AE').replace('Œ', 'OE')
    t = t.strip('.,;:!?()[]{}"\'*-_/\\|^~<>«»·•')
    return t.lower()

def align(a, b):
    """Word alignment. Returns list of (op, a_words, b_words) for non-equal runs, plus counts."""
    ka, kb = [key(x) for x in a], [key(x) for x in b]
    # punctuation-only tokens have empty keys; drop them from the comparison
    ia = [i for i, k in enumerate(ka) if k]; ib = [i for i, k in enumerate(kb) if k]
    sa, sb = [ka[i] for i in ia], [kb[i] for i in ib]
    sm = difflib.SequenceMatcher(None, sa, sb, autojunk=False)
    diffs, equal = [], 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            equal += i2 - i1
        else:
            diffs.append((op, [a[ia[i]] for i in range(i1, i2)], [b[ib[j]] for j in range(j1, j2)],
                          (ia[i1] if i1 < len(ia) else len(a)), (ib[j1] if j1 < len(ib) else len(b))))
    return diffs, equal, len(sa), len(sb)
