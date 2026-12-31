"""Four readings: ABBYY 2008 (IA hOCR), Apple Vision, Marker fast (Indra), Marker VLM (Surya 2.5)."""
import json, sys, os, collections
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import *
enter_data()
pages = json.load(open('scg_pages.json'))
vis = {int(p['path'][-8:-4]): p for p in json.load(open('vision_nocorr.json'))}
leaves = [n for n in sorted(vis) if n >= 16 and all(os.path.exists(f'{d}/leaf{n:04d}/leaf{n:04d}.json') for d in ('marker_fast', 'marker_vlm'))]
names = ['abbyy', 'vision', 'mfast', 'mvlm']
tot = collections.Counter(); runs = collections.Counter()
for n in leaves:
    R = {'abbyy': join_lines(abbyy_lines(pages[n])), 'vision': join_lines(vision_lines(vis[n])),
         'mfast': marker_words(f'marker_fast/leaf{n:04d}/leaf{n:04d}.json'), 'mvlm': marker_words(f'marker_vlm/leaf{n:04d}/leaf{n:04d}.json')}
    for i, a in enumerate(names):
        tot['w_' + a] += len([w for w in R[a] if key(w)])
        for b in names[i + 1:]:
            d, eq, la, lb = align(R[a], R[b])
            runs[(a, b)] += len(d); tot[('eq', a, b)] += eq
    # pivot on each engine: fraction of its words that no other engine confirms / that all confirm
    for a in names:
        ka = [key(w) for w in R[a]]; idx = [i for i, k in enumerate(ka) if k]
        conf = collections.Counter()
        for b in names:
            if b == a: continue
            kb = [key(w) for w in R[b]]; ib = [i for i, k in enumerate(kb) if k]
            sm = difflib.SequenceMatcher(None, [ka[i] for i in idx], [kb[i] for i in ib], autojunk=False)
            for blk in sm.get_matching_blocks():
                for t in range(blk.size): conf[idx[blk.a + t]] += 1
        for i in idx:
            tot[(a, conf[i])] += 1
P = len(leaves); print('running-text pages:', P, leaves)
print('words per page:', {a: round(tot['w_' + a] / P) for a in names})
print('difference runs per page, pairwise:')
for (a, b), v in runs.items(): print(f'   {a:7s}~{b:7s} {v / P:5.1f}   word agreement {tot[("eq", a, b)] / tot["w_" + a]:.4f}')
print('for each engine: share of its words confirmed by 3 / 2 / 1 / 0 other engines')
for a in names:
    w = tot['w_' + a]
    print(f'   {a:7s} ' + '  '.join(f'{k}: {tot[(a, k)] / w:.4f}' for k in (3, 2, 1, 0)))
