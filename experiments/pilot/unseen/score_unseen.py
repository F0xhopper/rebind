"""Score every reading of the third set against its answer key: pages from two obscure books in scans that
were put online after the models were trained.

  python unseen/score_unseen.py [-v]

  u1-u4  Birmingham 1876, plain prose (one page has a footnote and verse in small type)
  u5-u8  Reading 1743, long s, italics, catchwords and signature marks

Body text only, as in score_vlm.py: the first truth line (running head or page number) is left out, and on
u5-u8 the last line (signature mark and catchword) too; a reading that has them loses them as well. A word
broken across the page end (u5 ends "con-") is left out on both sides. Spaces around an em dash are ignored,
and an em dash read as a hyphen or an en dash is not counted, like other punctuation.
Words are compared after folding case, quotes, ligatures and the long s, and without the punctuation around
them; the long s is then counted on its own, as in set 2.

The answer key is the text all the readings agree on. Every place where any reading differed from the others
was checked against the page image, and in each the image agreed with the Claude Opus reading, so the key
files are that reading. Its punctuation and capitals were not checked one by one, and are not scored.
"""
import os, sys, re, json, difflib, collections, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.dirname(HERE)
sys.path.insert(0, PILOT)
from readings import join_lines, key, box_lines, DATA
import score_vlm as V

PAGES = {'u1': 'parker0030', 'u2': 'parker0070', 'u3': 'parker0110', 'u4': 'parker0150',
         'u5': 'ingram0020', 'u6': 'ingram0040', 'u7': 'ingram0060', 'u8': 'ingram0080'}
PART = {'1876': ('u1', 'u2', 'u3', 'u4'), '1743': ('u5', 'u6', 'u7', 'u8')}
FOOT = {'u5': 1, 'u6': 1, 'u7': 1, 'u8': 1}            # truth lines at the foot: signature mark and catchword
VLM = (('claude haiku api high', 'haiku55api_high'), ('claude sonnet api', 'sonnet56api'), ('claude haiku api', 'haiku55api'), ('claude haiku api no think', 'haiku55api_nothink'), ('gpt-6.2 sol', 'gpt62sol'), ('gpt-6 luna', 'gpt6luna'), ('gemini 3.5 flash-lite', 'gemini35lite'), ('mistral ocr 4.1', 'mistral'), ('lightonocr-3 4b', 'lighton4b'),
       ('lightonocr-3 0.8b', 'lighton08'), ('paddleocr-vl 1.8', 'paddle18_page'))
BOX = (('google vision', 'gvision'), ('kraken catmus-print', 'kraken_catmus'), ('kraken pp-ocrv6', 'kraken_ppocr'),
       ('tesseract eng', 'tess_eng'), ('tesseract enm', 'tess_enm'))

def text_lines(path):
    return [l.rstrip('\n') for l in open(path, encoding='utf-8') if l.strip()] if os.path.exists(path) else None

EITHER = {'coeliac': 'caeliac'}     # u6: an italic ligature that can be read as ae or oe; both spellings are accepted
def k(w): x = key(w); return EITHER.get(x, x)

def dashes(l):
    """Spaces around an em dash do not matter, and neither does a dash read as an en dash or a spaced hyphen."""
    return re.sub(r'(?<![A-Za-zſ])-\s+', '—', re.sub(r'\s*[—–]\s*|\s+-\s+', '—', l))

def words(lines):
    return [w for w in join_lines([dashes(l) for l in lines]) if key(w)]

def load(u):
    """{'truth': words, reader: words or None}, body text only."""
    tl = text_lines(os.path.join(HERE, 'truth', u + '.txt')); f = FOOT.get(u, 0)
    head, foot = tl[0].split(), (' '.join(tl[-f:]).split() if f else [])
    truth = words(tl[1:len(tl) - f]); frag = truth.pop() if truth[-1].endswith('-') else None
    def trim(lines):
        if not lines: return None
        w = V.drop_tail(V.drop_lead(words(lines), head), foot) if foot else V.drop_lead(words(lines), head)
        if frag and w and key(w[-1]).startswith(key(frag)): w.pop()      # the page-end fragment, alone or run into the catchword
        return w
    R = {'truth': truth}
    for m in ('opus', 'sonnet', 'haiku'):
        R['claude ' + m] = trim(text_lines(os.path.join(HERE, 'claude_probe', m, u + '.txt')))
    for label, name in VLM: R[label] = trim(V.read(name, PAGES[u]))
    for label, folder in BOX:
        p = os.path.join(DATA, 'unseen', folder, PAGES[u] + '.json')
        R[label] = trim(box_lines(p)) if os.path.exists(p) else None
    return R

def score(part, verbose):
    us = PART[part]; tot = collections.defaultdict(collections.Counter); errs = collections.defaultdict(list)
    for u in us:
        R = load(u); truth = R['truth']; a = [k(t) for t in truth]
        for name, hyp in R.items():
            if name == 'truth': continue
            c = tot[name]
            if hyp is None: c['missing'] += 1; continue
            sm = difflib.SequenceMatcher(None, a, [k(t) for t in hyp], autojunk=False)
            c['N'] += len(truth); c['ls'] += sum('ſ' in t for t in truth)
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == 'equal':
                    for t, y in zip(truth[i1:i2], hyp[j1:j2]):
                        if 'ſ' in t: c['kept' if V.bare(y) == V.bare(t) else ('as_s' if 'ſ' not in y else 'mixed')] += 1
                    continue
                if op == 'replace':
                    c['S'] += min(i2 - i1, j2 - j1); c['D'] += max(0, (i2 - i1) - (j2 - j1)); c['I'] += max(0, (j2 - j1) - (i2 - i1))
                elif op == 'delete': c['D'] += i2 - i1
                else: c['I'] += j2 - j1
                errs[name].append((u, truth[i1:i2], hyp[j1:j2]))
    long_s = part == '1743'
    print(f"{'reader':24s} words  sub del ins    WER" + ('    long-s words: kept ſ / wrote s / mixed / misread' if long_s else ''))
    for name, c in tot.items():
        if not c['N']: continue
        line = f"{name:24s} {c['N']:5d} {c['S']:4d} {c['D']:3d} {c['I']:3d}  {(c['S'] + c['D'] + c['I']) / c['N'] * 100:5.2f}%"
        if long_s: line += f"      {c['kept']:4d} / {c['as_s']:3d} / {c['mixed']:2d} / {c['ls'] - c['kept'] - c['as_s'] - c['mixed']:3d}"
        print(line + (f"   ({c['missing']} of {len(us)} pages missing)" if c['missing'] else ''))
        if verbose:
            for u, t, r in errs[name]: print(f'      {u}: truth {t} -> read {r}')

if __name__ == '__main__':
    verbose = '-v' in sys.argv
    print('set 3, Birmingham 1876, a scan added to the Internet Archive in December 2026 (body text)')
    score('1876', verbose)
    print('\nset 3, Reading 1743, long s, a scan added to the Internet Archive in December 2026 (body text)')
    score('1743', verbose)
