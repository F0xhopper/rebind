"""Read the test pages with a local vision model served by llama.cpp's llama-server.

  llama-server -m MODEL.gguf --mmproj MMPROJ.gguf --port 8118 -c 16384 -np 1 -ngl 99
  python local_vlm.py NAME [--url http://127.0.0.1:8118] [--prompt TEXT] [--max-edge PX]
                           [--temp T] [--top-p P] [--max-tokens N] [--only PAGE ...]

Writes data/vlm_NAME/<page>.md (the model's reply, unchanged) and data/vlm_NAME/run.json
(seconds, tokens and settings per page). Pages: the four truth pages of set 1 and the six of set 2.
Score with score_vlm.py. Needs Pillow only when --max-edge is given.
"""
import os, sys, json, time, base64, io, argparse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import DATA, TRUTH_LEAVES

PAGES = [(f'leaf{n:04d}', os.path.join(DATA, 'img', f'leaf{n:04d}.jpg')) for n in TRUTH_LEAVES]
PAGES += [(p, os.path.join(DATA, 'hard', 'img', p + '.jpg'))
          for p in ('burke0030', 'burke0060', 'burke0100', 'burke0150', 'leon0120', 'leon0260')]
PAGES += [(p, os.path.join(DATA, 'unseen', 'img', p + '.jpg')) for p in ('parker0030', 'parker0070', 'parker0110', 'parker0150', 'ingram0020', 'ingram0040', 'ingram0060', 'ingram0080')
          if os.path.exists(os.path.join(DATA, 'unseen', 'img', p + '.jpg'))]     # the third set, fetched by unseen/fetch_unseen.sh

def image_bytes(path, max_edge):
    if not max_edge:
        return open(path, 'rb').read(), 'image/jpeg'
    from PIL import Image
    im = Image.open(path).convert('RGB')
    if max(im.size) > max_edge:
        im.thumbnail((max_edge, max_edge), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, format='PNG')
    return buf.getvalue(), 'image/png'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name'); ap.add_argument('--url', default='http://127.0.0.1:8118')
    ap.add_argument('--prompt', default=''); ap.add_argument('--max-edge', type=int, default=0)
    ap.add_argument('--temp', type=float, default=0.0); ap.add_argument('--top-p', type=float, default=1.0)
    ap.add_argument('--max-tokens', type=int, default=6000); ap.add_argument('--only', nargs='*')
    a = ap.parse_args()
    out = os.path.join(DATA, 'vlm_' + a.name); os.makedirs(out, exist_ok=True)
    log_path = os.path.join(out, 'run.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else {}
    for page, path in PAGES:
        if a.only and page not in a.only: continue
        data, mime = image_bytes(path, a.max_edge)
        content = [{'type': 'image_url', 'image_url': {'url': f'data:{mime};base64,' + base64.b64encode(data).decode()}}]
        if a.prompt: content.append({'type': 'text', 'text': a.prompt})
        body = {'messages': [{'role': 'user', 'content': content}], 'max_tokens': a.max_tokens,
                'temperature': a.temp, 'top_p': a.top_p, 'seed': 1, 'cache_prompt': False}
        req = urllib.request.Request(a.url + '/v1/chat/completions', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        t0 = time.time()
        try:
            r = json.load(urllib.request.urlopen(req, timeout=1800))
        except Exception as e:
            detail = e.read().decode('utf-8', 'replace')[:400] if hasattr(e, 'read') else ''
            print(f'{page}: FAILED {e} {detail}'); log[page] = {'error': str(e) + ' ' + detail}; continue
        secs = time.time() - t0
        ch = r['choices'][0]; text = ch['message'].get('content') or ''
        with open(os.path.join(out, page + '.md'), 'w', encoding='utf-8') as f: f.write(text)
        u = r.get('usage', {})
        log[page] = {'seconds': round(secs, 1), 'prompt_tokens': u.get('prompt_tokens'),
                     'completion_tokens': u.get('completion_tokens'), 'finish': ch.get('finish_reason'),
                     'prompt': a.prompt, 'max_edge': a.max_edge, 'temp': a.temp, 'top_p': a.top_p}
        print(f"{page}: {secs:6.1f} s  image+prompt {u.get('prompt_tokens')} tok  out {u.get('completion_tokens')} tok  "
              f"finish={ch.get('finish_reason')}  {len(text.split())} words")
        json.dump(log, open(log_path, 'w'), indent=1)

if __name__ == '__main__':
    main()
