"""Six harder pages: 1757 English with the long s (h1-h4) and 1882 Latin in two columns (h5-h6).

  python hard/score_hard.py            # both tables
  python hard/score_hard.py -v NAME    # also list NAME's errors on h1-h4, or NAME's differences from opus on h5-h6

h1-h4 are scored against truth/ (see README: the text three Claude models agreed on, then read against
the page images). h5-h6 have no truth: the table counts word differences between pairs of readings.
Engine outputs are read from ../data/hard/, written there by
  PILOT_DATA=data/hard python tesseract_ocr.py <tessdata> eng enm script/Latin lat eng+lat
  PILOT_DATA=data/hard python kraken_ocr.py catmus <model> burke0030 burke0060 burke0100 burke0150
  ./vision_ocr 0 data/hard/img/*.jpg > data/hard/vision_nocorr.json
"""
import sys, os, json, re, difflib, unicodedata, collections, html
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from readings import join_lines, vision_lines, box_lines, key
DATA = os.path.join(os.path.dirname(HERE), 'data', 'hard')
PAGES = {'h1': 'burke0030', 'h2': 'burke0060', 'h3': 'burke0100', 'h4': 'burke0150', 'h5': 'leon0120', 'h6': 'leon0260'}
MODELS = ('opus', 'sonnet', 'haiku')
TESS = ('eng', 'enm', 'script_Latin', 'lat', 'eng_lat')

def claude(model, h):
    p = os.path.join(HERE, 'claude_probe', model, h + '.txt')
    return [l.rstrip('\n') for l in open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else None

def engine(folder, h, native_order=False):
    p = os.path.join(DATA, folder, PAGES[h] + '.json')
    if not os.path.exists(p): return None
    if native_order:   # the engine's own reading order (needed on two-column pages)
        return [unicodedata.normalize('NFC', l['t']) for l in json.load(open(p, encoding='utf-8'))['lines']]
    return box_lines(p)

def archive_text(h):
    """The Tesseract 5.3.0 text the Internet Archive publishes for the Burke scan."""
    p = os.path.join(DATA, 'burke_hocr.html')
    if not PAGES[h].startswith('burke') or not os.path.exists(p): return None
    pages = re.split(r"<div class=['\"]ocr_page['\"]", open(p, encoding='utf-8').read())
    out = []
    for m in re.finditer(r"<span class=['\"]ocr_line['\"].*?</span>\s*(?=<span class=['\"]ocr_line|</p>)", pages[int(PAGES[h][-4:]) + 1], flags=re.S):
        words = re.findall(r"<span class=['\"]ocrx_word['\"][^>]*>(.*?)</span>", m.group(0), flags=re.S)
        t = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', w)) for w in words).strip()
        if t: out.append(t)
    return out

def vision(h):
    p = os.path.join(DATA, 'vision_nocorr.json')
    if not os.path.exists(p): return None
    pages = {os.path.basename(x['path'])[:-4]: x for x in json.load(open(p, encoding='utf-8'))}
    return vision_lines(pages[PAGES[h]])

def words(lines): return [w for w in join_lines(lines) if key(w)]
def bare(w): return unicodedata.normalize('NFC', w).strip('.,;:!?()[]{}"\'*-_/\\|^~')
verbose = sys.argv[sys.argv.index('-v') + 1] if '-v' in sys.argv else None

# ---- h1-h4: against truth; the comparison key folds the long s to s, so "ſuffers" = "suffers" but "fuffers" is an error
tot = collections.defaultdict(collections.Counter)
for h in ('h1', 'h2', 'h3', 'h4'):
    truth = words(open(os.path.join(HERE, 'truth', h + '.txt'), encoding='utf-8').read().split('\n'))
    R = {'claude ' + m: claude(m, h) for m in MODELS}
    R.update({'tesseract ' + l.replace('_', '+' if l == 'eng_lat' else '/'): engine('tess_' + l, h) for l in TESS})
    R['kraken catmus-print'] = engine('kraken_catmus', h)
    R['archive.org text (tesseract 5.3.0 eng)'] = archive_text(h)
    R['apple vision'] = vision(h)
    for name, lines in R.items():
        if lines is None: continue
        hyp = words(lines); a = [key(t) for t in truth]; b = [key(t) for t in hyp]
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False); c = tot[name]; c['N'] += len(truth)
        c['ls'] += sum('ſ' in t for t in truth)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == 'equal':
                for t, y in zip(truth[i1:i2], hyp[j1:j2]):
                    if 'ſ' in t: c['kept' if bare(y) == bare(t) else ('as_s' if 'ſ' not in y else 'mixed')] += 1
                continue
            if op == 'replace':
                c['S'] += min(i2 - i1, j2 - j1); c['D'] += max(0, (i2 - i1) - (j2 - j1)); c['I'] += max(0, (j2 - j1) - (i2 - i1))
            elif op == 'delete': c['D'] += i2 - i1
            else: c['I'] += j2 - j1
            if verbose and verbose in name: print('   ', h, truth[i1:i2], '->', hyp[j1:j2])
print('h1-h4, London 1757, long s')
print(f"{'reading':40s} words  sub del ins    WER   of {max(c['ls'] for c in tot.values())} long-s words: kept ſ / wrote s / mixed / misread")
for name, c in tot.items():
    print(f"{name:40s} {c['N']:5d} {c['S']:4d} {c['D']:3d} {c['I']:3d}  {(c['S'] + c['D'] + c['I']) / c['N'] * 100:5.1f}%   {c['kept']:15d} / {c['as_s']:3d} / {c['mixed']:2d} / {c['ls'] - c['kept'] - c['as_s'] - c['mixed']:3d}")

# ---- h5-h6: no truth; body text only (margin notes left out), differences between pairs of readings
def body(lines):
    out = []
    for l in lines:
        if l.strip() == '[margin]': break
        if not l.strip().startswith('[column'): out.append(l)
    return out
print('\nh5-h6, Rome 1882, Latin, two columns: word differences between pairs of readings (body text)')
for h in ('h5', 'h6'):
    R = {'claude ' + m: words(body(claude(m, h))) for m in MODELS}
    for l in ('lat', 'script_Latin'):
        e = engine('tess_' + l, h, native_order=True)
        if e: R['tesseract ' + l.replace('_', '/')] = words(e)
    names = list(R); print(' ', h, {k: len(v) for k, v in R.items()})
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            sm = difflib.SequenceMatcher(None, [key(w) for w in R[x]], [key(w) for w in R[y]], autojunk=False)
            ops = [o for o in sm.get_opcodes() if o[0] != 'equal']
            short = [o for o in ops if max(o[2] - o[1], o[4] - o[3]) <= 3]
            print(f"    {x:22s} ~ {y:22s} {len(short):3d} short differences, {len(ops) - len(short)} longer runs (reading-order or apparatus placement)")
            if verbose and verbose in y and x == 'claude opus':
                for op, i1, i2, j1, j2 in short: print('       ', R[x][i1:i2], '|', R[y][j1:j2])
