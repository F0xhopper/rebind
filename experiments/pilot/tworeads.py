"""Does a second reading catch the first reading's mistakes?

  python tworeads.py [-v]

For each pair (first reading, second reading) on the eight truth pages:
  errors   word errors of the first reading against the truth (note markers left out: they get their own check)
  flagged  how many of those sit where the two readings differ, so a comparison would send them to be settled
  missed   errors where both readings agree on the same wrong text
  flags    all places where the two readings differ, per page: the work the settling step has to do
Words are compared with the same key as the scorers (case, punctuation, ligatures and the long s folded).
"""
import os, sys, re, difflib, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from readings import join_lines, key, truth_lines, box_lines, TRUTH_LEAVES, DATA
from score_probe import split_markers, probe_words
import score_vlm as V

verbose = '-v' in sys.argv
def plain(words): return [w for w in words if not w.startswith('^') and key(w)]
def sup(words):   # an engine that writes real superscript digits
    return [re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]+', '', w) for w in words]
def ops(a, b):
    sm = difflib.SequenceMatcher(None, [key(w) for w in a], [key(w) for w in b], autojunk=False)
    return [o for o in sm.get_opcodes() if o[0] != 'equal']

def set1(n):
    head = open(os.path.join(HERE, 'claude_probe', 'opus', f'page{n:04d}.txt'), encoding='utf-8').readline().split()
    def vlm(name):
        l = V.read(name, f'leaf{n:04d}'); return l and plain(V.drop_lead(V.marker_words(l), head))
    def box(folder):
        p = os.path.join(DATA, folder, f'leaf{n:04d}.json')
        return plain(split_markers(V.drop_lead(sup(join_lines(box_lines(p))), head))) if os.path.exists(p) else None
    R = {'truth': plain(split_markers(join_lines(truth_lines(n))))}
    for m in ('haiku', 'sonnet', 'opus'):
        R['claude ' + m] = plain(probe_words(os.path.join(HERE, 'claude_probe', m, f'page{n:04d}.txt')))
    R['lightonocr-3 0.8b'] = vlm('lighton08'); R['paddleocr-vl 1.8'] = vlm('paddle18_page'); R['mistral ocr 4.1'] = vlm('mistral')
    R['tesseract'] = box('tess_eng'); R['kraken'] = box('kraken_ppocr')
    return R

def set2(h):
    page = V.HARD[h]
    tl = [l for l in open(os.path.join(HERE, 'hard', 'truth', h + '.txt'), encoding='utf-8').read().split('\n') if l.strip()]
    head, foot = tl[0].split(), ' '.join(tl[-V.FOOT[h]:]).split()
    def trim(words): return plain(V.drop_tail(V.drop_lead(words, head), foot))
    def box(folder):
        p = os.path.join(DATA, 'hard', folder, page + '.json')
        return trim(join_lines(box_lines(p))) if os.path.exists(p) else None
    R = {'truth': plain(join_lines(tl[1:-V.FOOT[h]]))}
    for m in ('haiku', 'sonnet', 'opus'):
        R['claude ' + m] = trim(join_lines([l.rstrip('\n') for l in open(os.path.join(HERE, 'hard', 'claude_probe', m, h + '.txt'), encoding='utf-8') if l.strip()]))
    for label, name in (('lightonocr-3 0.8b', 'lighton08'), ('paddleocr-vl 1.8', 'paddle18_page'), ('mistral ocr 4.1', 'mistral')):
        l = V.read(name, page); R[label] = l and trim(join_lines(l))
    R['tesseract'] = box('tess_enm'); R['kraken'] = box('kraken_catmus')
    return R

FIRST = ('claude haiku', 'claude sonnet', 'claude opus', 'mistral ocr 4.1', 'lightonocr-3 0.8b', 'paddleocr-vl 1.8')
SECOND = ('tesseract', 'kraken', 'lightonocr-3 0.8b', 'paddleocr-vl 1.8')
for title, pages, load, note in (('set 1, 1920s English (second readings: tesseract eng, kraken pp-ocrv6)', TRUTH_LEAVES, set1, ''),
                                 ('set 2, London 1757 (second readings: tesseract enm, kraken catmus-print)', list(V.HARD), set2, '')):
    print(title); print(f"{'first reading':20s} {'second reading':20s} errors flagged missed   flags/page")
    tot = collections.defaultdict(collections.Counter); missed = collections.defaultdict(list)
    for p in pages:
        R = load(p)
        for a in FIRST:
            if not R.get(a): continue
            errs = ops(R['truth'], R[a])
            for b in SECOND:
                if b == a or not R.get(b): continue
                diff = ops(R[a], R[b]); c = tot[a, b]; c['pages'] += 1; c['flags'] += len(diff); c['E'] += len(errs)
                for op, i1, i2, j1, j2 in errs:
                    if any(a1 <= j2 and a2 >= j1 for _, a1, a2, _, _ in diff): c['F'] += 1
                    else: missed[a, b].append((p, R['truth'][i1:i2], R[a][j1:j2]))
    for (a, b), c in tot.items():
        print(f"{a:20s} {b:20s} {c['E']:5d} {c['F']:7d} {c['E'] - c['F']:6d}   {c['flags'] / c['pages']:8.1f}")
        if verbose:
            for p, t, r in missed[a, b]: print(f'      missed on {p}: truth {t} -> both read {r}')
    print()
