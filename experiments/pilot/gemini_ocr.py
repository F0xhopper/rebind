"""Read the test pages with a Gemini model through Google's Interactions API. A paid service.

  GEMINI_API_KEY=... python gemini_ocr.py NAME --model gemini-3.5-flash-lite [--thinking LEVEL] [--modern] [--only PAGE ...]

Writes data/vlm_NAME/<page>.md (the reply, unchanged), <page>.json (the whole response) and run.json.
One page image per request, with the same instructions the Claude readings were given (see the README).
Requests are sent with store=false, so Google does not keep them for later turns.
Score with score_vlm.py.
"""
import os, sys, json, time, base64, argparse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA
from local_vlm import PAGES

PROMPT = ("This is a transcription accuracy test. Transcribe the scanned book page exactly as printed, using only your own "
          "reading of the image. Transcribe every printed character on the page from top to bottom. Keep the printed line "
          "breaks: one printed line per output line. Keep end-of-line hyphens as printed. Do not rejoin words. Do not correct, "
          "modernise or complete anything. Spell every word, numeral and abbreviation exactly as printed, even if it looks odd "
          "or old-fashioned. If a character is unreadable, write [?]. Do not guess from memory of any text you may recognise: "
          "write only what is on the page. Where the page prints a long s, write ſ, not s and not f. Write superscript footnote "
          "numbers as a caret and the number. A page printed in two columns: transcribe the whole left column first, then the "
          "right. Notes printed in the outer margins go last, under a line reading [margin]. Ignore handwriting, stains, "
          "show-through and library stamps. Reply with the transcription only, as plain text.")

LONG_S = 'Where the page prints a long s, write ſ, not s and not f. '
assert LONG_S in PROMPT

def reply_text(r):
    """The model's text from an Interactions response, whichever of the documented shapes it comes in."""
    if isinstance(r.get('output_text'), str): return r['output_text']
    out = []
    for step in r.get('steps') or r.get('outputs') or []:
        if step.get('type') in ('model_output', 'text', None) or 'content' in step:
            c = step.get('content', step)
            for part in (c if isinstance(c, list) else [c]):
                if isinstance(part, dict) and part.get('type', 'text') == 'text' and isinstance(part.get('text'), str): out.append(part['text'])
    return ''.join(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name'); ap.add_argument('--model', required=True); ap.add_argument('--thinking')
    ap.add_argument('--only', nargs='*'); ap.add_argument('--show', action='store_true', help='print the response keys')
    ap.add_argument('--modern', action='store_true', help='leave the sentence about the long s out of the prompt')
    a = ap.parse_args()
    key = os.environ.get('GEMINI_API_KEY')
    if not key: sys.exit('set GEMINI_API_KEY')
    out = os.path.join(DATA, 'vlm_' + a.name); os.makedirs(out, exist_ok=True)
    log_path = os.path.join(out, 'run.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else {}
    for page, path in PAGES:
        if a.only and page not in a.only: continue
        body = {'model': a.model, 'store': False,
                'input': [{'type': 'text', 'text': PROMPT.replace(LONG_S, '') if a.modern else PROMPT},
                          {'type': 'image', 'data': base64.b64encode(open(path, 'rb').read()).decode(), 'mime_type': 'image/jpeg'}]}
        if a.thinking: body['generation_config'] = {'thinking_level': a.thinking}
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/interactions', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json', 'x-goog-api-key': key, 'Api-Revision': '2026-05-20',
                                              'User-Agent': os.environ.get('USER_AGENT', 'book-ocr-research/0.1')})
        t0 = time.time()
        try:
            r = json.load(urllib.request.urlopen(req, timeout=600))
        except Exception as e:
            detail = e.read().decode('utf-8', 'replace')[:400] if hasattr(e, 'read') else ''
            print(f'{page}: FAILED {e} {detail}'); log[page] = {'error': f'{e} {detail}'}; continue
        secs = time.time() - t0; text = reply_text(r)
        if a.show:
            print('response keys:', list(r)); print('usage:', r.get('usage'))
            print('steps:', [(s.get('type'), list(s)) for s in (r.get('steps') or r.get('outputs') or [])][:6])
        with open(os.path.join(out, page + '.md'), 'w', encoding='utf-8') as f: f.write(text)
        json.dump(r, open(os.path.join(out, page + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        log[page] = {'seconds': round(secs, 1), 'model': r.get('model', a.model), 'usage': r.get('usage'),
                     'thinking': a.thinking, 'finish': r.get('status', 'stop')}
        print(f"{page}: {secs:5.1f} s  status={r.get('status')}  usage={json.dumps(r.get('usage'))[:230]}  {len(text.split())} words")
        json.dump(log, open(log_path, 'w'), indent=1)

if __name__ == '__main__':
    main()
