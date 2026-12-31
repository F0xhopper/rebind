"""Read the test pages with Mistral's OCR API. A paid service: about $4 per 1,000 pages at the time of writing.

  MISTRAL_API_KEY=... python mistral_ocr.py [NAME] [--model mistral-ocr-latest] [--headers] [--only PAGE ...]

Writes data/vlm_NAME/<page>.md (the page's Markdown, unchanged), <page>.json (the whole response, with
blocks and word confidence scores) and run.json. NAME defaults to mistral. Score with score_vlm.py.
--headers asks the service to move running heads and footers out of the Markdown.
One image per request, sent as a data URI. Nothing but the page image and the options is sent.
"""
import os, sys, json, time, base64, argparse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA
from local_vlm import PAGES

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name', nargs='?', default='mistral'); ap.add_argument('--model', default='mistral-ocr-latest')
    ap.add_argument('--headers', action='store_true'); ap.add_argument('--only', nargs='*')
    a = ap.parse_args()
    key = os.environ.get('MISTRAL_API_KEY')
    if not key: sys.exit('set MISTRAL_API_KEY')
    out = os.path.join(DATA, 'vlm_' + a.name); os.makedirs(out, exist_ok=True)
    log_path = os.path.join(out, 'run.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else {}
    for page, path in PAGES:
        if a.only and page not in a.only: continue
        body = {'model': a.model, 'include_blocks': True, 'confidence_scores_granularity': 'word',
                'document': {'type': 'image_url', 'image_url': 'data:image/jpeg;base64,' + base64.b64encode(open(path, 'rb').read()).decode()}}
        if a.headers: body.update(extract_header=True, extract_footer=True)
        req = urllib.request.Request('https://api.mistral.ai/v1/ocr', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key,
                                              'User-Agent': os.environ.get('USER_AGENT', 'book-ocr-research/0.1')})
        t0 = time.time()
        try:
            r = json.load(urllib.request.urlopen(req, timeout=300))
        except Exception as e:
            detail = e.read().decode('utf-8', 'replace')[:300] if hasattr(e, 'read') else ''
            print(f'{page}: FAILED {e} {detail}'); log[page] = {'error': f'{e} {detail}'}; continue
        secs = time.time() - t0
        pg = r['pages'][0]; md = pg.get('markdown') or ''
        with open(os.path.join(out, page + '.md'), 'w', encoding='utf-8') as f: f.write(md)
        json.dump(r, open(os.path.join(out, page + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        u = r.get('usage_info') or {}
        log[page] = {'seconds': round(secs, 1), 'model': r.get('model'), 'pages_processed': u.get('pages_processed'),
                     'blocks': len(pg.get('blocks') or []), 'headers': a.headers, 'finish': 'stop'}
        print(f"{page}: {secs:5.1f} s  model={r.get('model')}  billed pages={u.get('pages_processed')}  "
              f"blocks={len(pg.get('blocks') or [])}  {len(md.split())} words")
        json.dump(log, open(log_path, 'w'), indent=1)

if __name__ == '__main__':
    main()
