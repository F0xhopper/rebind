"""For one leaf: list Vision lines where the engines disagree and build a contact sheet of those line crops."""
import json, sys, os, re
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import *
enter_data()
from PIL import Image, ImageDraw, ImageFont

pages = json.load(open('scg_pages.json'))
vis = {int(p['path'][-8:-4]): p for p in json.load(open('vision_nocorr.json'))}

def vision_rows(page):
    ls = sorted(page['lines'], key=lambda l: ((l['b'][1] + l['b'][3]) / 2, l['b'][0]))
    rows = []
    for l in ls:
        cy = (l['b'][1] + l['b'][3]) / 2
        if rows and abs(cy - rows[-1][0]) < 0.6 * (l['b'][3] - l['b'][1]):
            rows[-1][1].append(l)
        else:
            rows.append([cy, [l]])
    return [sorted(r, key=lambda l: l['b'][0]) for _, r in rows]

def words_with_rows(rows):
    """Words (hyphen-joined like join_lines) with the row index each started on."""
    out, carry, carry_row = [], None, None
    for ri, r in enumerate(rows):
        toks = ' '.join(l['t'] for l in r).split()
        if not toks: continue
        first_row = ri
        if carry is not None:
            toks[0] = carry + toks[0]; first_row = carry_row; carry = None
        if len(toks[-1]) > 1 and toks[-1].endswith('-') and toks[-1][-2].isalpha():
            carry, carry_row = toks.pop()[:-1], ri
        for k, t in enumerate(toks):
            out.append((t, first_row if k == 0 else ri))
    if carry is not None: out.append((carry + '-', carry_row))
    return out

def run(n, outdir='sheets'):
    os.makedirs(outdir, exist_ok=True)
    rows = vision_rows(vis[n])
    vw = words_with_rows(rows)
    V = [w for w, _ in vw]
    others = {'abbyy': join_lines(abbyy_lines(pages[n]))}
    for name, d in (('mfast', 'marker_fast'), ('mvlm', 'marker_vlm')):
        p = f'{d}/leaf{n:04d}/leaf{n:04d}.json'
        if os.path.exists(p): others[name] = marker_words(p)
    flagged = {}
    for name, W in others.items():
        diffs, *_ = align(V, W)
        for op, wa, wb, ia, ib in diffs:
            ri = vw[min(ia, len(vw) - 1)][1]
            flagged.setdefault(ri, []).append(f'{name}: {" ".join(wa)!r} vs {" ".join(wb)!r}')
    img = Image.open(f'img/leaf{n:04d}.jpg').convert('RGB')
    strips, notes = [], []
    for ri in sorted(flagged):
        r = rows[ri]
        y0 = max(0, min(l['b'][1] for l in r) - 14); y1 = min(img.height, max(l['b'][3] for l in r) + 14)
        strips.append((ri, img.crop((0, y0, img.width, y1))))
        notes.append((ri, ' '.join(l['t'] for l in r), flagged[ri]))
    if strips:
        H = sum(s.height + 34 for _, s in strips)
        sheet = Image.new('RGB', (img.width, H), 'white'); d = ImageDraw.Draw(sheet); y = 0
        try: font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 26)
        except Exception: font = None
        for ri, s in strips:
            d.text((8, y + 2), f'row {ri}', fill=(200, 0, 0), font=font); y += 34
            sheet.paste(s, (0, y)); y += s.height
        sheet.save(f'{outdir}/leaf{n:04d}.png')
    with open(f'{outdir}/leaf{n:04d}.txt', 'w') as f:
        for ri, t, fl in notes:
            f.write(f'row {ri}: VISION: {t}\n')
            for x in fl: f.write(f'      {x}\n')
    return len(rows), len(strips)

if __name__ == '__main__':
    for n in map(int, sys.argv[1:]):
        print(n, run(n))
