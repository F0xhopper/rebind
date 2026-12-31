"""Read the test pages with Google Cloud Vision's document text detection. A paid service: a conventional
OCR engine that returns a box and a confidence for every word.

  GOOGLE_CREDENTIALS_JSON='{...service account key...}' python google_vision_ocr.py [--only PAGE ...]

Writes data/gvision/<leaf>.json, data/hard/gvision/<page>.json and data/unseen/gvision/<page>.json in the same
shape as tesseract_ocr.py and kraken_ocr.py (lines with word boxes and confidences), so readings.box_lines()
loads them, and <page>.raw.json beside each (the text annotation as returned).
The service-account request is signed in memory with the `cryptography` package; nothing is written to disk.
"""
import os, sys, json, time, base64, argparse, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA
from local_vlm import PAGES

def access_token(sa):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b'=')
    now = int(time.time())
    claim = {'iss': sa['client_email'], 'scope': 'https://www.googleapis.com/auth/cloud-platform', 'aud': sa['token_uri'], 'iat': now, 'exp': now + 900}
    msg = b64(json.dumps({'alg': 'RS256', 'typ': 'JWT'}).encode()) + b'.' + b64(json.dumps(claim).encode())
    key = serialization.load_pem_private_key(sa['private_key'].encode(), password=None)
    jwt = msg + b'.' + b64(key.sign(msg, padding.PKCS1v15(), hashes.SHA256()))
    data = urllib.parse.urlencode({'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer', 'assertion': jwt.decode()}).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(sa['token_uri'], data=data), timeout=60))['access_token']

def box(poly):
    xs = [v.get('x', 0) for v in poly.get('vertices', [])]; ys = [v.get('y', 0) for v in poly.get('vertices', [])]
    return [min(xs), min(ys), max(xs), max(ys)] if xs else [0, 0, 0, 0]

def lines_of(full):
    """Words grouped into printed lines. Vision returns punctuation and the parts of a hyphenated word as separate
    "words" and marks what follows each one (a space, a line end, a line-end hyphen, or nothing) on its last symbol:
    pieces with nothing between them are joined back into one word."""
    out = []; cur = []; glue = False
    for pg in full.get('pages', []):
        for blk in pg.get('blocks', []):
            for para in blk.get('paragraphs', []):
                for w in para.get('words', []):
                    text = ''.join(s.get('text', '') for s in w.get('symbols', []))
                    brk = ((w['symbols'][-1].get('property') or {}).get('detectedBreak') or {}).get('type') if w.get('symbols') else None
                    if brk == 'HYPHEN': text += '-'
                    b1 = box(w['boundingBox']); c1 = round(100 * w.get('confidence', 0), 1)
                    if cur and glue:
                        b0 = cur[-1]['b']; cur[-1]['t'] += text; cur[-1]['c'] = min(cur[-1]['c'], c1)
                        cur[-1]['b'] = [min(b0[0], b1[0]), min(b0[1], b1[1]), max(b0[2], b1[2]), max(b0[3], b1[3])]
                    else:
                        cur.append({'t': text, 'b': b1, 'c': c1})
                    glue = brk is None
                    if brk in ('EOL_SURE_SPACE', 'LINE_BREAK', 'HYPHEN'):
                        out.append(cur); cur = []
                if cur: out.append(cur); cur = []
                glue = False
    res = []
    for ws in out:
        b = [min(w['b'][0] for w in ws), min(w['b'][1] for w in ws), max(w['b'][2] for w in ws), max(w['b'][3] for w in ws)]
        res.append({'b': b, 'w': ws, 't': ' '.join(w['t'] for w in ws)})
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--only', nargs='*'); a = ap.parse_args()
    raw = os.environ.get('GOOGLE_CREDENTIALS_JSON', '').strip()
    if not raw: sys.exit('set GOOGLE_CREDENTIALS_JSON to the text of a service-account key')
    sa = json.loads(raw[1:-1] if raw[:1] in '"\'' else raw); tok = access_token(sa)
    for page, path in PAGES:
        if a.only and page not in a.only: continue
        folder = os.path.join(os.path.dirname(os.path.dirname(path)), 'gvision'); os.makedirs(folder, exist_ok=True)
        body = {'requests': [{'image': {'content': base64.b64encode(open(path, 'rb').read()).decode()}, 'features': [{'type': 'DOCUMENT_TEXT_DETECTION'}]}]}
        req = urllib.request.Request('https://vision.googleapis.com/v1/images:annotate', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + tok, 'x-goog-user-project': sa['project_id'],
                                              'User-Agent': os.environ.get('USER_AGENT', 'book-ocr-research/0.1')})
        t0 = time.time()
        try:
            resp = json.load(urllib.request.urlopen(req, timeout=180))['responses'][0]
        except urllib.error.HTTPError as e:
            print(f'{page}: FAILED HTTP {e.code}'); continue
        secs = time.time() - t0; lines = lines_of(resp.get('fullTextAnnotation') or {})
        json.dump(resp.get('fullTextAnnotation') or {}, open(os.path.join(folder, page + '.raw.json'), 'w', encoding='utf-8'), ensure_ascii=False)   # the response as returned
        json.dump({'path': os.path.basename(path), 'seconds': round(secs, 2), 'lines': lines}, open(os.path.join(folder, page + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        print(f"{page}: {secs:4.1f} s  {len(lines)} lines  {sum(len(l['w']) for l in lines)} words")

if __name__ == '__main__':
    main()
