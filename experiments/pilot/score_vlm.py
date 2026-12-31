"""Score local vision-model readings (written by local_vlm.py) against the hand-checked truth.

  python score_vlm.py [NAME ...] [-v]        # NAME = a data/vlm_NAME folder; default: all of them

These models write reflowed Markdown, not printed lines, and most leave out running heads, page numbers,
signature marks and catchwords. So this scorer compares the body text only:
  set 1 (1920s): the truth already has no running head; a running head at the start of a reading is dropped.
  set 2 (1757):  the running head (first truth line) and the catchword and signature mark at the foot are
                 dropped from the truth, and from a reading when it has them.
Markdown marks are removed; a footnote marker written <sup>1</sup>, $^{1}$, [^1], ¹ or ^1 counts as a marker.
A word the model left split as "impos- sible" is rejoined, as the line-based scorers do for printed line ends.
The scores are therefore a little kinder than score.py and score_hard.py: see the README.
"""
import os, sys, re, glob, json, html, collections, difflib, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from readings import join_lines, key, truth_lines, TRUTH_LEAVES, DATA
from score_probe import split_markers, k2, wer

SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789')
HARD = {'h1': 'burke0030', 'h2': 'burke0060', 'h3': 'burke0100', 'h4': 'burke0150'}
FOOT = {'h1': 1, 'h2': 1, 'h3': 2, 'h4': 2}      # truth lines at the foot that are catchword / signature mark

def md_lines(text):
    """Markdown or light HTML -> plain text lines, with note markers written ^N."""
    t = unicodedata.normalize('NFC', html.unescape(text))
    t = re.sub(r'<!--.*?-->', ' ', t, flags=re.S)
    t = re.sub(r'<br\s*/?>|</p>|</div>|</h\d>|</li>|</tr>', '\n', t, flags=re.I)
    t = re.sub(r'<sup>\s*(\d{1,2})\s*</sup>', r'^\1', t, flags=re.I)
    t = re.sub(r'\$\s*\^\{?\s*(\d{1,2})\s*\}?\s*\$', r'^\1', t)
    t = re.sub(r'\\\(\s*\^\{?\s*(\d{1,2})\s*\}?\s*\\\)', r'^\1', t)
    t = re.sub(r'\[\^(\d{1,2})\]:?', r'^\1', t)
    t = re.sub(r'([⁰¹²³⁴⁵⁶⁷⁸⁹]{1,2})', lambda m: '^' + m.group(1).translate(SUP), t)
    t = re.sub(r'<[^>]+>', ' ', t)
    out = []
    for l in t.split('\n'):
        l = re.sub(r'^\s*(#{1,6}|>|[-+*]|\d+\\\.)\s+', lambda m: (m.group(1)[:-2] + '. ') if m.group(1)[0].isdigit() else '', l)
        l = l.replace('**', '').replace('__', '').replace('\\*', '*').replace('\\_', '_').replace('\\.', '.')
        l = re.sub(r'(?<![A-Za-z0-9])[*_]([^*_\n]+)[*_](?![A-Za-z0-9])', r'\1', l)
        l = re.sub(r'([A-Za-zſ])- ([a-zſ])', r'\1\2', l)      # a line-end hyphen the model kept inside a paragraph
        if l.strip() and not re.fullmatch(r'\s*(```\w*|---+|\*\*\*+)\s*', l): out.append(l.strip())
    return out

def marker_words(lines):
    out = []
    for w in join_lines(lines):
        m = re.match(r'^(.+?)\^(\d{1,2})([.,;:"”’\')]*)$', w)
        if m: out += [m.group(1) + m.group(3), '^' + m.group(2)]
        elif re.match(r'^\^\d{1,2}[.)]?$', w): out.append(w.strip('^.)'))
        else: out.append(w)
    return out

def drop_lead(words, lead):
    """Drop a running head from the start of a reading: leading words that all belong to `lead`."""
    ks = [key(w) for w in lead if key(w)]; i = 0
    while i < len(words) and i < len(ks) + 1 and (key(words[i]) in ks or not key(words[i])): i += 1
    return words[i:] if i >= max(1, len(ks) - 1) else words

def drop_tail(words, tail):
    ks = [key(w) for w in tail if key(w)]; w = list(words)
    while w and ks and key(w[-1]) in ks: w.pop()
    return w

def unspace(l):
    """Letter-spaced capitals, as old books print headings and running heads (S E C T.), written as one word."""
    return re.sub(r'(?<![A-Za-z])(?:[A-Z] ){2,}[A-Z](?![A-Za-z])', lambda m: m.group(0).replace(' ', ''), l)

def read(name, page):
    p = os.path.join(DATA, 'vlm_' + name, page + '.md')
    return md_lines(open(p, encoding='utf-8').read()) if os.path.exists(p) else None

def secs(name, pages):
    p = os.path.join(DATA, 'vlm_' + name, 'run.json')
    if not os.path.exists(p): return ''
    log = json.load(open(p)); s = [log[x]['seconds'] for x in pages if x in log and 'seconds' in log[x]]
    return f'{sum(s) / len(s):5.1f} s/page' if s else ''

def missing(c): return f"   ({c['missing']} of 4 pages missing)" if c['missing'] else ''

def set1(name, verbose):
    c = collections.Counter(); errs_all = []
    for n in TRUTH_LEAVES:
        lines = read(name, f'leaf{n:04d}')
        if lines is None: c['missing'] += 1; continue
        head = open(os.path.join(HERE, 'claude_probe', 'opus', f'page{n:04d}.txt'), encoding='utf-8').readline().split()
        truth = split_markers(join_lines(truth_lines(n)))
        N, S, D, I, M, H, errs = wer(truth, split_markers(drop_lead(marker_words(lines), head)))   # split_markers: a marker written as a plain digit glued to its word
        c['N'] += N; c['S'] += S; c['D'] += D; c['I'] += I; c['M'] += M; c['H'] += H; errs_all += [(n, e) for e in errs]
    if not c['N']: return None
    print(f"{name:26s} {c['N']:5d} {c['S']:4d} {c['D']:3d} {c['I']:3d}  {(c['S']+c['D']+c['I'])/c['N']*100:6.2f}%  {c['H']:2d}/{c['M']}   {secs(name, [f'leaf{n:04d}' for n in TRUTH_LEAVES])}{missing(c)}")
    if verbose:
        for n, (a, b) in errs_all: print(f'      leaf {n}: truth {a} -> read {b}')
    return c

def bare(w): return unicodedata.normalize('NFC', w).strip('.,;:!?()[]{}"\'*-_/\\|^~')

def set2(name, verbose):
    c = collections.Counter()
    for h, page in HARD.items():
        lines = read(name, page)
        if lines is None: c['missing'] += 1; continue
        tl = [l for l in open(os.path.join(HERE, 'hard', 'truth', h + '.txt'), encoding='utf-8').read().split('\n') if l.strip()]
        head, foot = tl[0].split(), ' '.join(tl[-FOOT[h]:]).split()
        truth = [w for w in join_lines(tl[1:-FOOT[h]]) if key(w)]
        hyp = [w for w in drop_tail(drop_lead(join_lines([unspace(l) for l in lines]), head), foot) if key(w)]
        a = [key(t) for t in truth]; b = [key(t) for t in hyp]
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False); c['N'] += len(truth); c['ls'] += sum('ſ' in t for t in truth)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == 'equal':
                for t, y in zip(truth[i1:i2], hyp[j1:j2]):
                    if 'ſ' in t: c['kept' if bare(y) == bare(t) else ('as_s' if 'ſ' not in y else 'mixed')] += 1
                continue
            if op == 'replace':
                c['S'] += min(i2 - i1, j2 - j1); c['D'] += max(0, (i2 - i1) - (j2 - j1)); c['I'] += max(0, (j2 - j1) - (i2 - i1))
            elif op == 'delete': c['D'] += i2 - i1
            else: c['I'] += j2 - j1
            if verbose: print('      ', h, truth[i1:i2], '->', hyp[j1:j2])
    if not c['N']: return None
    print(f"{name:26s} {c['N']:5d} {c['S']:4d} {c['D']:3d} {c['I']:3d}  {(c['S']+c['D']+c['I'])/c['N']*100:6.1f}%   {c['kept']:4d} / {c['as_s']:3d} / {c['mixed']:2d} / {c['ls']-c['kept']-c['as_s']-c['mixed']:3d}   {secs(name, list(HARD.values()))}{missing(c)}")
    return c

if __name__ == '__main__':
    verbose = '-v' in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith('-')] or sorted(os.path.basename(d)[4:] for d in glob.glob(os.path.join(DATA, 'vlm_*')))
    print('set 1, 1920s English with footnotes (body text)')
    print(f"{'reader':26s} words  sub del ins   WER     markers  speed")
    for n in names: set1(n, verbose)
    print('\nset 2, London 1757, long s (body text, running head and catchword left out)')
    print(f"{'reader':26s} words  sub del ins    WER    long-s words: kept ſ / wrote s / mixed / misread")
    for n in names: set2(n, verbose)

# ---- set 2, h5-h6 (Rome 1882, Latin, two columns): no truth, so count differences from the Claude Opus reading
def latin(names, verbose):
    def opus(h):
        out = []
        for l in open(os.path.join(HERE, 'hard', 'claude_probe', 'opus', h + '.txt'), encoding='utf-8'):
            if l.strip() == '[margin]': break
            if l.strip() and not l.strip().startswith('[column'): out.append(l.rstrip('\n'))
        return [w for w in join_lines(out) if key(w)]
    print('\nset 2, Rome 1882, Latin in two columns: differences from the Claude Opus reading (body text)')
    print(f"{'reader':26s} page  words (opus)  short differences  longer runs  finish")
    for n in names:
        log = os.path.join(DATA, 'vlm_' + n, 'run.json'); log = json.load(open(log)) if os.path.exists(log) else {}
        for h, page in (('h5', 'leon0120'), ('h6', 'leon0260')):
            lines = read(n, page)
            if lines is None: continue
            if '[margin]' in lines: lines = lines[:lines.index('[margin]')]      # readings made with the Claude prompt
            lines = [l for l in lines if not l.startswith('[column')]
            a = opus(h); b = [w for w in join_lines(lines) if key(w)]
            sm = difflib.SequenceMatcher(None, [key(w) for w in a], [key(w) for w in b], autojunk=False)
            ops = [o for o in sm.get_opcodes() if o[0] != 'equal']
            short = [o for o in ops if max(o[2] - o[1], o[4] - o[3]) <= 3]
            print(f"{n:26s} {h}   {len(b):5d} ({len(a)})   {len(short):8d}   {len(ops) - len(short):12d}        {log.get(page, {}).get('finish', '')}")
            if verbose:
                for op, i1, i2, j1, j2 in short: print('       ', a[i1:i2], '|', b[j1:j2])

if __name__ == '__main__':
    latin(names, verbose)
