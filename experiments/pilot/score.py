"""Score each engine against adjudicated truth on four pages (running header excluded)."""
import json, sys, re, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import *
from sheet import vision_rows
enter_data()
pages = json.load(open('scg_pages.json'))
vis = {int(p['path'][-8:-4]): p for p in json.load(open('vision_nocorr.json'))}
visc = {int(p['path'][-8:-4]): p for p in json.load(open('vision_corr.json'))}
MARK = re.compile(r'^(.*[A-Za-z][.,:;]?|:)(\d{1,2})$')

SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789')
SUPRUN = re.compile(r'^(.*?)([⁰¹²³⁴⁵⁶⁷⁸⁹]{1,2})$')

def split_markers(words):
    out = []
    for w in words:
        m = SUPRUN.match(w)          # an engine that writes real superscript digits has seen the marker
        if m:
            if m.group(1): out.append(m.group(1))
            out.append('^' + m.group(2).translate(SUP)); continue
        m = MARK.match(w)
        if m and not re.match(r'^[ivxlcIVXLC]+\.?$', m.group(1)):
            out += [m.group(1), '^' + m.group(2)]
        else:
            out.append(w)
    return out

def k2(t): return t if t.startswith('^') else key(t)

def wer(truth, hyp):
    a = [k2(t) for t in truth if k2(t)]; b = [k2(t) for t in hyp if k2(t)]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    S = D = I = 0; errs = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'replace':
            S += min(i2 - i1, j2 - j1); D += max(0, (i2 - i1) - (j2 - j1)); I += max(0, (j2 - j1) - (i2 - i1))
        elif op == 'delete': D += i2 - i1
        elif op == 'insert': I += j2 - j1
        if op != 'equal': errs.append((a[i1:i2], b[j1:j2]))
    mk_t = [t for t in a if t.startswith('^')]
    # marker recall: markers matched in alignment
    hit = sum(blk.size and sum(1 for t in a[blk.a:blk.a + blk.size] if t.startswith('^')) for blk in sm.get_matching_blocks())
    return len(a), S, D, I, len(mk_t), hit, errs

tot = collections.defaultdict(lambda: collections.Counter()); allerrs = collections.defaultdict(list)
for n in TRUTH_LEAVES:
    rows = vision_rows(vis[n])
    truth = split_markers(join_lines(truth_lines(n)))
    hdr = [key(w) for w in ' '.join(l['t'] for l in rows[0]).split()]
    def drop_header(words):
        # remove the running header words from the start of a reading if present
        w = list(words); i = 0
        while i < len(hdr) + 2 and i < len(w) and any(key(w[i]) == h or key(w[i]).replace('i','1') == h.replace('i','1') for h in hdr): i += 1
        return w[i:]
    R = {'abbyy 2008 (IA)': drop_header(join_lines(abbyy_lines(pages[n]))),
         'apple vision': join_lines([' '.join(l['t'] for l in r) for r in rows[1:]]),
         'apple vision +langcorr': join_lines([' '.join(l['t'] for l in r) for r in vision_rows(visc[n])[1:]]),
         'marker fast (indra)': marker_words(f'marker_fast/leaf{n:04d}/leaf{n:04d}.json'),
         'marker vlm (surya 2.5)': marker_words(f'marker_vlm/leaf{n:04d}/leaf{n:04d}.json')}
    for label, d in (('tesseract 5.5 eng', 'tess_eng'), ('tesseract 5.5 script/Latin', 'tess_script_Latin'),
                     ('tesseract 5.5 eng+lat', 'tess_eng_lat'), ('kraken catmus-print', 'kraken_catmus'),
                     ('kraken pp-ocrv6 medium', 'kraken_ppocr')):
        f = f'{d}/leaf{n:04d}.json'
        if os.path.exists(f): R[label] = drop_header(join_lines(box_lines(f)))
    for name, w in R.items():
        N, S, D, I, M, H, errs = wer(truth, split_markers(w))
        c = tot[name]; c['N'] += N; c['S'] += S; c['D'] += D; c['I'] += I; c['M'] += M; c['H'] += H
        allerrs[name] += [(n, e) for e in errs]
print(f"{'engine':26s} words  sub del ins  WER     markers found")
for name, c in tot.items():
    print(f"{name:26s} {c['N']:5d} {c['S']:4d} {c['D']:3d} {c['I']:3d}  {(c['S']+c['D']+c['I'])/c['N']*100:5.2f}%  {c['H']}/{c['M']}")
if len(sys.argv) > 1:
    for name in allerrs:
        print('\n==', name)
        for n, (a, b) in allerrs[name]: print(f'   leaf {n}: truth {a} -> read {b}')
