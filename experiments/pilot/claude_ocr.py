"""Read the test pages with a Claude model through the Claude API. A paid service.

  python claude_ocr.py NAME --model claude-haiku-5-5 [--effort LEVEL] [--no-thinking] [--only PAGE ...]

Signs in with whatever the Anthropic SDK finds: `ant auth login` or ANTHROPIC_API_KEY.
Writes data/vlm_NAME/<page>.md (the reply, unchanged), <page>.json (the whole response) and run.json.
One full-size page image per request, with the instructions the other hosted readers were given (see
gemini_ocr.py). The sentence about the long s is left out for the books printed without one, as for the
GPT readings. A refusal is recorded, not passed to another model. Score with score_vlm.py.
"""
import os, sys, json, time, base64, argparse, concurrent.futures
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA
from local_vlm import PAGES
from gemini_ocr import PROMPT, LONG_S
from openai_ocr import MODERN

PRICE = {'claude-haiku-5-5': (0.10, 0.50), 'claude-sonnet-5-6': (2, 10), 'claude-opus-5-6': (4, 20)}      # $ per million tokens, in and out

def client():
    import anthropic
    return anthropic.Anthropic(max_retries=5)

def image_part(path):
    return {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': base64.b64encode(open(path, 'rb').read()).decode()}}

def ask(c, model, content, max_tokens, effort=None, no_thinking=False):
    """One request. Returns the message and its text."""
    extra = {}
    if effort: extra['output_config'] = {'effort': effort}
    if no_thinking: extra['thinking'] = {'type': 'disabled'}
    with c.messages.stream(model=model, max_tokens=max_tokens, messages=[{'role': 'user', 'content': content}], **extra) as s:
        m = s.get_final_message()
    return m, ''.join(b.text for b in m.content if b.type == 'text')

def cost(model, usage):
    i, o = PRICE[model]
    return (usage.input_tokens * i + usage.output_tokens * o) / 1e6

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name'); ap.add_argument('--model', required=True, choices=sorted(PRICE)); ap.add_argument('--effort')
    ap.add_argument('--no-thinking', action='store_true'); ap.add_argument('--only', nargs='*')
    ap.add_argument('--workers', type=int, default=6, help='pages sent at the same time')
    a = ap.parse_args(); c = client()
    out = os.path.join(DATA, 'vlm_' + a.name); os.makedirs(out, exist_ok=True)
    log_path = os.path.join(out, 'run.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else {}
    total = 0; todo = [(p, f) for p, f in PAGES if not a.only or p in a.only]
    def one(job):
        page, path = job
        prompt = PROMPT.replace(LONG_S, '') if page.startswith(MODERN) else PROMPT
        t0 = time.time()
        try: m, text = ask(c, a.model, [image_part(path), {'type': 'text', 'text': prompt}], 16000, a.effort, a.no_thinking)
        except Exception as e: return page, None, f'{type(e).__name__}: {str(e)[:400]}', 0
        return page, m, text, time.time() - t0
    pool = concurrent.futures.ThreadPoolExecutor(a.workers)
    for page, m, text, secs in pool.map(one, todo):
        if m is None:
            print(f'{page}: FAILED {text}'); log[page] = {'error': text}; json.dump(log, open(log_path, 'w'), indent=1); continue
        usd = cost(a.model, m.usage); total += usd
        with open(os.path.join(out, page + '.md'), 'w', encoding='utf-8') as f: f.write(text)
        with open(os.path.join(out, page + '.json'), 'w', encoding='utf-8') as f: f.write(m.to_json())
        log[page] = {'seconds': round(secs, 1), 'model': m.model, 'usage': m.usage.to_dict(), 'effort': a.effort,
                     'no_thinking': a.no_thinking, 'finish': m.stop_reason, 'usd': round(usd, 6)}
        json.dump(log, open(log_path, 'w'), indent=1)
        print(f'{page}: {secs:5.1f} s  {m.stop_reason}  in={m.usage.input_tokens}  out={m.usage.output_tokens}  ${usd:.5f}  {len(text.split())} words')
    print(f'total ${total:.4f}')

if __name__ == '__main__':
    main()
