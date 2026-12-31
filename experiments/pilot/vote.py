"""Three-way comparison over all sample pages: pairwise agreement and majority vote."""
import json, sys, glob, os, collections
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import *
enter_data()

pages = json.load(open('scg_pages.json'))
vis = {int(p['path'][-8:-4]): p for p in json.load(open('vision_nocorr.json'))}
visc = {int(p['path'][-8:-4]): p for p in json.load(open('vision_corr.json'))}
leaves = sorted(vis)
TEXT_LEAVES = [n for n in leaves if n >= 16]   # running text only; front matter is reported separately

def three_way(a, b, c):
    """Use a as the pivot. For each pivot word, what do b and c say? Returns per-engine 'outvoted' counts."""
    ka = [key(x) for x in a]
    def mapping(x):
        kx = [key(t) for t in x]
        ia = [i for i, k in enumerate(ka) if k]; ix = [i for i, k in enumerate(kx) if k]
        sm = difflib.SequenceMatcher(None, [ka[i] for i in ia], [kx[i] for i in ix], autojunk=False)
        m = {}
        for blk in sm.get_matching_blocks():
            for t in range(blk.size):
                m[ia[blk.a + t]] = ix[blk.b + t]
        return m
    mb, mc = mapping(b), mapping(c)
    n = sum(1 for k in ka if k)
    all3 = sum(1 for i, k in enumerate(ka) if k and i in mb and i in mc)
    only_b = sum(1 for i, k in enumerate(ka) if k and i in mb and i not in mc)   # c outvoted
    only_c = sum(1 for i, k in enumerate(ka) if k and i in mc and i not in mb)   # b outvoted
    none = sum(1 for i, k in enumerate(ka) if k and i not in mb and i not in mc) # a alone
    return n, all3, only_b, only_c, none

rows = []
tot = collections.Counter()
for n in leaves:
    mp = f'marker_fast/leaf{n:04d}/leaf{n:04d}.json'
    if not os.path.exists(mp): continue
    A = join_lines(abbyy_lines(pages[n])); V = join_lines(vision_lines(vis[n])); M = marker_words(mp)
    VC = join_lines(vision_lines(visc[n]))
    dAV, eAV, la, lv = align(A, V); dAM, eAM, _, lm = align(A, M); dVM, eVM, _, _ = align(V, M)
    dVV, eVV, _, lvc = align(V, VC)
    nV, all3, vm_only, va_only, v_alone = three_way(V, M, A)
    rows.append((n, la, lv, lm, len(dAV), len(dAM), len(dVM), all3, nV, len(dVV)))
    if n in TEXT_LEAVES:
        tot['pages'] += 1; tot['A'] += la; tot['V'] += lv; tot['M'] += lm
        tot['dAV'] += len(dAV); tot['dAM'] += len(dAM); tot['dVM'] += len(dVM)
        tot['eAV'] += eAV; tot['eAM'] += eAM; tot['eVM'] += eVM
        tot['all3'] += all3; tot['nV'] += nV; tot['V_alone'] += v_alone; tot['A_outvoted'] += vm_only; tot['M_outvoted'] += va_only
        tot['dVV'] += len(dVV)
print('leaf  wA  wV  wM | runs A~V A~M V~M | all3/V | V corr-vs-nocorr runs')
for r in rows: print(f'{r[0]:4d} {r[1]:4d} {r[2]:4d} {r[3]:4d} | {r[4]:4d} {r[5]:4d} {r[6]:4d} | {r[7]:4d}/{r[8]:4d} | {r[9]}')
print(dict(tot))
p = tot['pages']
print(f"running-text pages: {p}; words/page A {tot['A']/p:.0f} V {tot['V']/p:.0f} M {tot['M']/p:.0f}")
print(f"difference runs per page: A~V {tot['dAV']/p:.1f}  A~M {tot['dAM']/p:.1f}  V~M {tot['dVM']/p:.1f}")
print(f"word agreement: A~V {tot['eAV']/tot['A']:.4f} of A; A~M {tot['eAM']/tot['A']:.4f} of A; V~M {tot['eVM']/tot['V']:.4f} of V")
print(f"of Vision's words: all three agree {tot['all3']/tot['nV']:.4f}; ABBYY outvoted {tot['A_outvoted']/tot['nV']:.4f}; Marker outvoted {tot['M_outvoted']/tot['nV']:.4f}; Vision alone {tot['V_alone']/tot['nV']:.4f}")
print(f"Vision language-correction on vs off: {tot['dVV']/p:.2f} difference runs per page")
