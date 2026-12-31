"""Read the test pages with an OpenAI model through the Responses API. A paid service.

  OPENAI_API_KEY=... python openai_ocr.py NAME --model gpt-6-luna [--effort LEVEL] [--detail LEVEL] [--only PAGE ...]

Writes data/vlm_NAME/<page>.md (the reply, unchanged), <page>.json (the whole response) and run.json.
One page image per request, with the instructions the other hosted readers were given (see gemini_ocr.py).
The sentence about the long s is sent only for the pages of set 2 and the 1743 pages of set 3, as it was
for the Claude readings. Reasoning effort and image detail are left at the model's defaults unless given.
Requests are sent with store=false. Score with score_vlm.py.
"""
import os, sys, json, time, base64, argparse, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA
from local_vlm import PAGES
from gemini_ocr import PROMPT, LONG_S

URL = 'https://api.openai.com/v1/responses'
MODERN = ('leaf', 'parker')          # page names of the books printed without a long s

def reply_text(r):
    """The text of the message items in a Responses reply, and any refusal."""
    out, refused = [], []
    for item in r.get('output') or []:
        if item.get('type') != 'message': continue
        for part in item.get('content') or []:
            if part.get('type') == 'output_text': out.append(part.get('text', ''))
            elif part.get('type') == 'refusal': refused.append(part.get('refusal', ''))
    return ''.join(out), ' '.join(refused)

def post(body, key, tries=4):
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key,
                                          'User-Agent': os.environ.get('USER_AGENT', 'book-ocr-research/0.1')})
    for attempt in range(tries):
        try:
            return json.load(urllib.request.urlopen(req, timeout=600)), None
        except urllib.error.HTTPError as e:
            detail = e.read().decode('utf-8', 'replace')[:400]
            if e.code not in (429, 500, 502, 503) or attempt == tries - 1: return None, f'HTTP {e.code} {detail}'
            time.sleep(15)
        except Exception as e:
            return None, f'{type(e).__name__}: {e}'

def image_part(path, detail=None):
    part = {'type': 'input_image', 'image_url': 'data:image/jpeg;base64,' + base64.b64encode(open(path, 'rb').read()).decode()}
    if detail: part['detail'] = detail
    return part

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name'); ap.add_argument('--model', required=True)
    ap.add_argument('--effort', help='reasoning effort; the default is the model\'s own')
    ap.add_argument('--detail', help='image detail: low, high, original or auto; the default is auto')
    ap.add_argument('--max-output', type=int, default=12000, help='cap on reasoning plus reply tokens for one page')
    ap.add_argument('--only', nargs='*')
    a = ap.parse_args()
    key = os.environ.get('OPENAI_API_KEY')
    if not key: sys.exit('set OPENAI_API_KEY')
    out = os.path.join(DATA, 'vlm_' + a.name); os.makedirs(out, exist_ok=True)
    log_path = os.path.join(out, 'run.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else {}
    for page, path in PAGES:
        if a.only and page not in a.only: continue
        prompt = PROMPT.replace(LONG_S, '') if page.startswith(MODERN) else PROMPT
        body = {'model': a.model, 'store': False, 'max_output_tokens': a.max_output,
                'input': [{'role': 'user', 'content': [{'type': 'input_text', 'text': prompt}, image_part(path, a.detail)]}]}
        if a.effort: body['reasoning'] = {'effort': a.effort}
        t0 = time.time(); r, err = post(body, key); secs = time.time() - t0
        if r is None:
            print(f'{page}: FAILED {err}'); log[page] = {'error': err}; json.dump(log, open(log_path, 'w'), indent=1); continue
        text, refused = reply_text(r)
        with open(os.path.join(out, page + '.md'), 'w', encoding='utf-8') as f: f.write(text)
        json.dump(r, open(os.path.join(out, page + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        log[page] = {'seconds': round(secs, 1), 'model': r.get('model', a.model), 'usage': r.get('usage'), 'effort': a.effort,
                     'detail': a.detail, 'finish': r.get('status'), 'incomplete': r.get('incomplete_details'), 'refusal': refused or None}
        u = r.get('usage') or {}
        print(f"{page}: {secs:5.1f} s  status={r.get('status')}  in={u.get('input_tokens')}  out={u.get('output_tokens')}  "
              f"reasoning={(u.get('output_tokens_details') or {}).get('reasoning_tokens')}  {len(text.split())} words{'  REFUSED ' + refused[:80] if refused else ''}")
        json.dump(log, open(log_path, 'w'), indent=1)

if __name__ == '__main__':
    main()
