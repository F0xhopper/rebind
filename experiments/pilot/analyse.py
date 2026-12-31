import json, sys, os, collections, re
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import *
enter_data()
pages = json.load(open('scg_pages.json'))
vis = {int(p['path'][-8:-4]): p for p in json.load(open('vision_nocorr.json'))}
visc = {int(p['path'][-8:-4]): p for p in json.load(open('vision_corr.json'))}
leaves = [n for n in sorted(vis) if n >= 16 and os.path.exists(f'marker_fast/leaf{n:04d}/leaf{n:04d}.json')]

print('### 1. Runs of 4+ words that ABBYY and Vision both have but Marker lacks (dropped text)')
for n in leaves:
    A = join_lines(abbyy_lines(pages[n])); V = join_lines(vision_lines(vis[n])); M = marker_words(f'marker_fast/leaf{n:04d}/leaf{n:04d}.json')
    dVM, *_ = align(V, M); dAM, *_ = align(A, M)
    for op, wa, wb, ia, ib in dVM:
        if len(wa) - len(wb) >= 4:
            # confirm ABBYY also has it
            ka = ' '.join(key(w) for w in A)
            frag = ' '.join(key(w) for w in wa[:4])
            print(f'  leaf {n}: Vision has {len(wa)} words, Marker {len(wb)}: {" ".join(wa)[:140]!r} -> {" ".join(wb)[:60]!r}   [ABBYY has it: {frag in ka}]')

print('\n### 2. Vision with language correction ON vs OFF (what the built-in language model changes)')
for n in leaves:
    V = join_lines(vision_lines(vis[n])); VC = join_lines(vision_lines(visc[n])); A = join_lines(abbyy_lines(pages[n]))
    d, *_ = align(V, VC)
    for op, wa, wb, ia, ib in d:
        print(f'  leaf {n}: off={wa} on={wb}')

print('\n### 3. Footnote zone: order and markers per engine')
for n in [32, 37, 100, 101, 136, 141, 144]:
    p = pages[n]
    ab = [l['t'] for l in p['lines'] if l['fs'] and l['fs'] <= 9 and l['b'][1] > p['h'] * 0.5]
    vv = [l for l in vis[n]['lines'] if l['b'][1] > vis[n]['h'] * 0.85 and l['b'][0] < vis[n]['w']*0.9]
    vv = sorted(vv, key=lambda l: (round(l['b'][1] / 40), l['b'][0]))
    mk = [b['text'].strip() for b in marker_blocks(f'marker_fast/leaf{n:04d}/leaf{n:04d}.json') if b['type'] == 'Footnote']
    print(f'  leaf {n}')
    print('    ABBYY :', ' || '.join(ab))
    print('    Vision:', ' || '.join(f"{l['t']}@({l['b'][0]},{l['b'][1]})" for l in vv))
    print('    Marker:', ' || '.join(mk))
