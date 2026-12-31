"""Tesseract readings of the sample pages, with word boxes and confidences.

Usage: python tesseract_ocr.py <tessdata dir> [lang ...]      (default langs: eng, script/Latin, eng+lat)
Writes data/tess_<lang>/leafNNNN.json. Uses the tesserocr wheel, which bundles Tesseract itself;
the language files come from https://github.com/tesseract-ocr/tessdata_best
"""
import os, sys, json, time, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA
import tesserocr
from tesserocr import PyTessBaseAPI, RIL, PSM, iterate_level

def read(api, path):
    api.SetImageFile(path); api.SetSourceResolution(int(os.environ.get('PPI', '400')))   # the pilot book was scanned at 400 ppi
    t0 = time.time(); api.Recognize(); secs = time.time() - t0
    lines, cur = [], None
    it = api.GetIterator()
    for w in iterate_level(it, RIL.WORD):
        if w.Empty(RIL.WORD): continue
        if w.IsAtBeginningOf(RIL.TEXTLINE) or cur is None:
            cur = {'b': list(w.BoundingBox(RIL.TEXTLINE)), 'w': []}; lines.append(cur)
        t = w.GetUTF8Text(RIL.WORD).strip()
        if t: cur['w'].append({'t': t, 'b': list(w.BoundingBox(RIL.WORD)), 'c': round(w.Confidence(RIL.WORD), 1)})
    lines = [dict(l, t=' '.join(x['t'] for x in l['w'])) for l in lines if l['w']]
    return {'path': os.path.basename(path), 'seconds': round(secs, 2), 'lines': lines}

if __name__ == '__main__':
    tessdata = os.path.abspath(sys.argv[1]); langs = sys.argv[2:] or ['eng', 'script/Latin', 'eng+lat']
    print('tesseract', tesserocr.tesseract_version().split()[1])
    for lang in langs:
        out = os.path.join(DATA, 'tess_' + lang.replace('/', '_').replace('+', '_')); os.makedirs(out, exist_ok=True)
        total = 0; n = 0
        with PyTessBaseAPI(path=tessdata, lang=lang, psm=PSM.AUTO) as api:
            for img in sorted(glob.glob(os.path.join(DATA, 'img', '*.jpg'))):
                r = read(api, img); total += r['seconds']; n += 1
                json.dump(r, open(os.path.join(out, os.path.basename(img)[:-4] + '.json'), 'w'), ensure_ascii=False)
        print(f'{lang}: {n} pages, {total / n:.2f} s/page')
