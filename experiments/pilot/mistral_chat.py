"""Read the test pages with a general Mistral model that accepts images (not Mistral OCR). A paid service.

  MISTRAL_API_KEY=... python mistral_chat.py NAME --model mistral-large-4 [--effort LEVEL] [--only PAGE ...]

Same instructions as the other hosted readers (see gemini_ocr.py), the long-s sentence only for the books that
print one. Everything else is left at the model's defaults. Writes data/vlm_NAME/; score with score_vlm.py.
"""
import os, sys, json, time, base64, argparse, concurrent.futures, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA
from local_vlm import PAGES
from gemini_ocr import PROMPT, LONG_S
from openai_ocr import MODERN

def post(body, key, tries=5):
    req = urllib.request.Request('https://api.mistral.ai/v1/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key, 'User-Agent': 'book-ocr-research/0.1'})
    for n in range(tries):
        try: return json.load(urllib.request.urlopen(req, timeout=150)), None
        except urllib.error.HTTPError as e:
            detail = e.read().decode('utf-8', 'replace')[:300]
            if e.code not in (429, 500, 502, 503) or n == tries - 1: return None, f'HTTP {e.code} {detail}'
            time.sleep(6)
        except Exception as e: return None, f'{type(e).__name__}: {e}'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('--model', required=True)
    ap.add_argument('--effort'); ap.add_argument('--only', nargs='*'); ap.add_argument('--workers', type=int, default=3); a = ap.parse_args()
    key = os.environ.get('MISTRAL_API_KEY') or sys.exit('set MISTRAL_API_KEY')
    out = os.path.join(DATA, 'vlm_' + a.name); os.makedirs(out, exist_ok=True); log_path = os.path.join(out, 'run.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else {}
    def one(job):
        page, path = job; prompt = PROMPT.replace(LONG_S, '') if page.startswith(MODERN) else PROMPT
        img = 'data:image/jpeg;base64,' + base64.b64encode(open(path, 'rb').read()).decode()
        body = {'model': a.model, 'max_tokens': 12000, 'messages': [{'role': 'user', 'content': [{'type': 'image_url', 'image_url': img}, {'type': 'text', 'text': prompt}]}]}
        if a.effort: body['reasoning_effort'] = a.effort
        t0 = time.time(); r, err = post(body, key); return page, r, err, time.time() - t0
    for page, r, err, secs in concurrent.futures.ThreadPoolExecutor(a.workers).map(one, [p for p in PAGES if not a.only or p[0] in a.only]):
        if r is None: print(f'{page}: FAILED {err}'); log[page] = {'error': err}
        else:
            ch = r['choices'][0]; text = ch['message'].get('content') or ''
            if isinstance(text, list): text = ''.join(p.get('text', '') for p in text if p.get('type') == 'text')      # thinking parts left out
            open(os.path.join(out, page + '.md'), 'w', encoding='utf-8').write(text)
            json.dump(r, open(os.path.join(out, page + '.json'), 'w', encoding='utf-8'), ensure_ascii=False); u = r.get('usage') or {}
            log[page] = {'seconds': round(secs, 1), 'model': r.get('model'), 'usage': u, 'effort': a.effort, 'finish': ch.get('finish_reason')}
            print(f"{page}: {secs:5.1f} s  {ch.get('finish_reason')}  in={u.get('prompt_tokens')}  out={u.get('completion_tokens')}  {len(text.split())} words")
        json.dump(log, open(log_path, 'w'), indent=1)

if __name__ == '__main__':
    main()
