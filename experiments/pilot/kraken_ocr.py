"""Kraken readings of the sample pages (neural baseline segmenter, then a recognition model).

Usage: python kraken_ocr.py <name> <model file> [image name without .jpg ...]
Writes data/kraken_<name>/leafNNNN.json (lines top to bottom, words with boxes and confidences).
Models tried: CATMuS-Print large (https://zenodo.org/records/10592716, CC BY 4.0) and
PP-OCRv6 medium for Kraken (https://zenodo.org/records/21788410, Apache-2.0).
"""
import os, sys, json, time, glob, re, subprocess, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA

def alto_lines(path):
    x = open(path, encoding='utf-8').read(); out = []
    for m in re.finditer(r'<TextLine\b([^>]*)>(.*?)</TextLine>', x, flags=re.S):
        words = []
        for s in re.finditer(r'<String\b([^>]*?)/?>', m.group(2)):
            a = dict(re.findall(r'(\w+)="([^"]*)"', s.group(1)))
            t = html.unescape(a.get('CONTENT', '')).strip()
            if not t: continue
            x0, y0 = int(float(a['HPOS'])), int(float(a['VPOS']))
            words.append({'t': t, 'b': [x0, y0, x0 + int(float(a['WIDTH'])), y0 + int(float(a['HEIGHT']))],
                          'c': round(float(a.get('WC', 0)) * 100, 1)})
        if words:
            b = [min(w['b'][0] for w in words), min(w['b'][1] for w in words),
                 max(w['b'][2] for w in words), max(w['b'][3] for w in words)]
            out.append({'b': b, 'w': words, 't': ' '.join(w['t'] for w in words)})
    return out

if __name__ == '__main__':
    name, model = sys.argv[1], os.path.abspath(sys.argv[2]); leaves = sys.argv[3:]
    kraken = os.path.join(os.path.dirname(sys.executable), 'kraken')
    out = os.path.join(DATA, 'kraken_' + name); os.makedirs(out, exist_ok=True)
    imgs = sorted(glob.glob(os.path.join(DATA, 'img', '*.jpg')))
    if leaves: imgs = [i for i in imgs if os.path.basename(i)[:-4] in leaves]
    total = 0
    for img in imgs:
        b = os.path.basename(img)[:-4]; xml = os.path.join(out, b + '.xml'); js = os.path.join(out, b + '.json')
        if os.path.exists(js): continue
        t0 = time.time()
        r = subprocess.run([kraken, '-a', '-i', img, xml, 'segment', '-bl', 'ocr', '-m', model], capture_output=True, text=True)
        secs = time.time() - t0; total += secs
        if r.returncode != 0 or not os.path.exists(xml):
            print(b, 'FAILED', r.stderr[-300:]); continue
        json.dump({'path': b + '.jpg', 'seconds': round(secs, 1), 'lines': alto_lines(xml)}, open(js, 'w'), ensure_ascii=False)
        os.remove(xml)
        print(b, f'{secs:.1f}s', flush=True)
    print(f'{name}: {len(imgs)} pages, {total / max(1, len(imgs)):.1f} s/page (includes model load each page)')
