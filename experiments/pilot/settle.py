"""The settling step: where two readings of a line differ, can a model that is shown the line pick the right one?

  python settle.py cases                                   # build the cases and the line strips
  GEMINI_API_KEY=... python settle.py ask NAME --model gemini-3.5-flash-lite     # paid: one small request a case
  OPENAI_API_KEY=... python settle.py ask NAME --model gpt-6.2-sol               # the same, to an OpenAI model
  python settle.py ask NAME --model claude-sonnet-5-6                            # the same, to a Claude model
  python settle.py score [-v] [--first claude]             # score every settle/answers/*.json

A case is one place, on a page that has an answer key (sets 1, 2 and 3), where a first reading by a vision
model and the second reading by Kraken differ by at most three words on either side. Left out: differences
at the very start or end of a page (where the scorers trim heads and catchwords), bare footnote markers,
differences of spacing, hyphens or punctuation only, and all but twenty of the cases where one engine read the long s as f. The strip is cut from the page image with
Kraken's own line boxes: the whole row or rows the place is printed in. The judge sees the strip and the two readings with a few words
of context, labelled A and B in an order that depends only on the case, and answers A, B, or N with what is
printed. It is not told which reading came from which engine, and never sees the answer key.

`cases` writes settle/cases.json (with the key and the kind of case) and, under data/settle/, ask.json (what
a judge is given: no key) and the strips. Answers are JSON lists of {"id", "choice", "text"}.
"""
import os, sys, re, json, time, base64, hashlib, difflib, argparse, collections, concurrent.futures, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from readings import key, DATA, TRUTH_LEAVES
import score_vlm as V
import tworeads as T
U = T.U

FIRST = ('claude haiku', 'claude sonnet', 'claude opus', 'gemini flash-lite', 'mistral ocr 4.1', 'lightonocr-3 4b', 'lightonocr-3 0.8b', 'paddleocr-vl 1.8')
OUT = os.path.join(DATA, 'settle'); ANSWERS = os.path.join(HERE, 'settle', 'answers'); CASES = os.path.join(HERE, 'settle', 'cases.json')
INSTRUCTIONS = (
    "This is a strip cut from a scanned book page: one to three printed lines. Two transcriptions of it differ at the place "
    "marked with double square brackets; (nothing) means that transcription has no word there.\n\nA: {A}\nB: {B}\n\n"
    "Look at the printed strip and decide what is printed at the marked place. Judge by the shapes of the letters, not by which "
    "word is more usual or more correct: old books contain misprints, old spellings and unusual names, and these must be kept "
    "as printed. Ignore differences outside the brackets, differences of capital letters and punctuation, and whether a long s "
    "is written ſ or s. A long s is the letter s: do not read it as f.\n\n"
    "Reply with one line only: A if transcription A matches the print at the marked place, B if transcription B does, or "
    "N followed by the printed word or words if neither does.")

def pages():
    for n in TRUTH_LEAVES:
        p = f'leaf{n:04d}'; yield 'set 1', p, (lambda n=n: T.set1(n)), os.path.join(DATA, 'img', p + '.jpg'), os.path.join(DATA, 'kraken_ppocr', p + '.json')
    for h, p in V.HARD.items():
        yield 'set 2', p, (lambda h=h: T.set2(h)), os.path.join(DATA, 'hard', 'img', p + '.jpg'), os.path.join(DATA, 'hard', 'kraken_catmus', p + '.json')
    for u, p in U.PAGES.items():
        folder = 'kraken_catmus' if u in U.PART['1743'] else 'kraken_ppocr'
        yield 'set 3', p, (lambda u=u: T.set3(u)), os.path.join(DATA, 'unseen', 'img', p + '.jpg'), os.path.join(DATA, 'unseen', folder, p + '.json')

def tokens_with_lines(path):
    """Kraken's tokens with the box of each one's printed line, in the order readings.vision_lines() reads them:
    rows by vertical centre, then left to right, so notes printed side by side come out as one row."""
    ls = sorted(json.load(open(path, encoding='utf-8'))['lines'], key=lambda l: ((l['b'][1] + l['b'][3]) / 2, l['b'][0])); rows = []
    for l in ls:
        cy = (l['b'][1] + l['b'][3]) / 2
        if rows and abs(cy - rows[-1][0]) < 0.6 * (l['b'][3] - l['b'][1]): rows[-1][1].append(l)
        else: rows.append([cy, [l]])
    out = []
    for _, r in rows:
        y0, y1 = min(l['b'][1] for l in r), max(l['b'][3] for l in r); x0, x1 = min(l['b'][0] for l in r), max(l['b'][2] for l in r)
        out += [(t, [x0, y0, x1, y1]) for l in sorted(r, key=lambda l: l['b'][0]) for t in l['t'].split()]       # the whole row
    return out

def truth_span(truth, first, i1, i2):
    """The answer-key words that stand where first[i1:i2] stands (i1 == i2: where the second reading has a word
    and the first has none)."""
    sm = difflib.SequenceMatcher(None, [key(w) for w in truth], [key(w) for w in first], autojunk=False); lo = hi = None
    for op, t1, t2, f1, f2 in sm.get_opcodes():
        word_for_word = op == 'equal' or (op == 'replace' and t2 - t1 == f2 - f1)
        if i2 > i1:
            if f2 <= i1 or f1 >= i2: continue
        elif not (f1 < i1 < f2 or (op == 'equal' and f1 <= i1 <= f2) or (op == 'delete' and f1 == i1)): continue
        a, b = (t1 + max(i1, f1) - f1, t1 + min(i2, f2) - f1) if word_for_word else (t1, t2)
        lo = a if lo is None else min(lo, a); hi = b if hi is None else max(hi, b)
    return truth[lo:hi] if lo is not None else []

def letters(words): return re.sub(r'[\W_]', '', ''.join(words).replace('ſ', 's')).lower()

def show(words, i1, i2):
    mid = ' '.join(words[i1:i2]) or '(nothing)'
    return ' '.join(words[max(0, i1 - 4):i1] + ['[[' + mid + ']]'] + words[i2:i2 + 4])

def build():
    from PIL import Image
    os.makedirs(os.path.join(OUT, 'strips'), exist_ok=True); os.makedirs(os.path.dirname(CASES), exist_ok=True)
    cases = {}; skipped = collections.Counter()
    for sett, page, load, img, kjson in pages():
        R = load(); truth, second = R['truth'], R['kraken']; im = None
        prov = tokens_with_lines(kjson)
        sm = difflib.SequenceMatcher(None, [key(w) for w in second], [key(t) for t, _ in prov], autojunk=False)
        box_of = {}
        for blk in sm.get_matching_blocks():
            for d in range(blk.size): box_of[blk.a + d] = prov[blk.b + d][1]
        for name in FIRST:
            first = R.get(name)
            if not first: continue
            for op, i1, i2, j1, j2 in T.ops(first, second):
                a, b = first[i1:i2], second[j1:j2]
                if len(a) > 3 or len(b) > 3: skipped['longer than three words'] += 1; continue
                if i1 == 0 or j1 == 0 or i2 >= len(first) or j2 >= len(second): skipped['at the page edge, where heads and catchwords are trimmed'] += 1; continue
                t = truth_span(truth, first, i1, i2); ka, kb, kt = [key(w) for w in a], [key(w) for w in b], [key(w) for w in t]
                if not kt and ka and kb: skipped['outside the answer key'] += 1; continue
                if any(re.fullmatch(r'[A-Za-zſ]+\*', w) for w in t): skipped['a word broken across the page end'] += 1; continue
                if (not a or not b) and all(re.fullmatch(r'\d{1,2}', x) for x in ka + kb): skipped['a footnote marker, which the scorers set aside'] += 1; continue
                if letters(a) == letters(b): skipped['the same letters: only spacing, hyphens or marks differ'] += 1; continue
                kind = 'first right' if ka == kt else 'second right' if kb == kt else 'neither right'
                cid = hashlib.sha1(json.dumps([page, kt, ka, kb]).encode()).hexdigest()[:10]
                if cid in cases: cases[cid]['first_readings'].append(name); continue
                # the strip must show the place itself: either its own rows are known, or the rows of the words on both sides are
                if not (j2 > j1 and all(j in box_of for j in range(j1, j2))) and not (j1 - 1 in box_of and j2 in box_of): skipped['no line box'] += 1; continue
                boxes = [box_of[j] for j in range(j1 - 1, j2 + 1) if j in box_of]
                boxes = [bx for bx in boxes if bx]
                if not boxes: skipped['no line box'] += 1; continue
                uniq = sorted({tuple(bx) for bx in boxes}, key=lambda bx: bx[1])
                if len(uniq) > 3: skipped['more than three lines'] += 1; continue
                im = im or Image.open(img).convert('RGB')
                x0, y0 = min(bx[0] for bx in uniq), min(bx[1] for bx in uniq); x1, y1 = max(bx[2] for bx in uniq), max(bx[3] for bx in uniq)
                strip = im.crop((max(0, x0 - 40), max(0, y0 - 25), min(im.width, x1 + 40), min(im.height, y1 + 25)))
                strip.save(os.path.join(OUT, 'strips', cid + '.jpg'), quality=90)
                swap = int(cid, 16) % 2 == 1          # which reading is shown as A depends only on the case
                fa, sb = show(first, i1, i2), show(second, j1, j2)
                cases[cid] = {'id': cid, 'set': sett, 'page': page, 'kind': kind, 'truth': t, 'first': a, 'second': b,
                              'first_readings': [name], 'A': sb if swap else fa, 'B': fa if swap else sb, 'A_is': 'second' if swap else 'first'}
    cs = sorted(cases.values(), key=lambda c: (c['set'], c['page'], c['id']))
    # one engine reading the long s as f makes most of the cases: keep the first twenty of those (the ids are hashes)
    same = [c for c in sorted(cs, key=lambda c: c['id']) if c['first_readings'] == ['mistral ocr 4.1'] and any('ſ' in w for w in c['truth'])]
    drop = {c['id'] for c in same[20:]}; cs = [c for c in cs if c['id'] not in drop]; skipped['more of one engine reading the long s as f'] = len(drop)
    json.dump(cs, open(CASES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump([{'id': c['id'], 'strip': os.path.join(OUT, 'strips', c['id'] + '.jpg'), 'A': c['A'], 'B': c['B']} for c in cs],
              open(os.path.join(OUT, 'ask.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    n = collections.Counter((c['set'], c['kind']) for c in cs)
    print(f'{len(cs)} cases'); [print(f'  {s}: {k}: {v}') for (s, k), v in sorted(n.items())]; print('left out:', dict(skipped))

def parse(reply):
    r = reply.strip().splitlines()[0].strip() if reply.strip() else ''
    m = re.match(r'^\W*([ABN])\b[\s:.,-]*(.*)$', r)
    return (m.group(1), m.group(2).strip().strip('"“”')) if m else ('?', r)

def gemini_reply(c, model, k):
    body = {'model': model, 'store': False, 'input': [{'type': 'text', 'text': INSTRUCTIONS.format(A=c['A'], B=c['B'])},
            {'type': 'image', 'data': base64.b64encode(open(c['strip'], 'rb').read()).decode(), 'mime_type': 'image/jpeg'}]}
    req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/interactions', data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'x-goog-api-key': k, 'Api-Revision': '2026-05-20',
                                          'User-Agent': os.environ.get('USER_AGENT', 'book-ocr-research/0.1')})
    for attempt in range(6):                      # the free and low tiers allow only a few requests a minute
        try:
            r = json.load(urllib.request.urlopen(req, timeout=300)); break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or attempt == 5: print(c['id'], 'FAILED', e, e.read().decode('utf-8', 'replace')[:200]); return None, {}
            time.sleep(20)
        except Exception as e:
            print(c['id'], 'FAILED', e); return None, {}
    return ' '.join(p.get('text', '') for s in r.get('steps', []) if s.get('type') == 'model_output' for p in s.get('content', []) if p.get('type') == 'text'), {}

def openai_reply(c, model, k):
    import openai_ocr as O
    body = {'model': model, 'store': False, 'max_output_tokens': 4000,
            'input': [{'role': 'user', 'content': [{'type': 'input_text', 'text': INSTRUCTIONS.format(A=c['A'], B=c['B'])}, O.image_part(c['strip'])]}]}
    r, err = O.post(body, k)
    if r is None: print(c['id'], 'FAILED', err); return None, {}
    u = r.get('usage') or {}
    return O.reply_text(r)[0], {'in': u.get('input_tokens', 0), 'out': u.get('output_tokens', 0)}

def claude_reply(c, model, k, effort=None):
    """k is an Anthropic client here, not a key."""
    import claude_ocr as C
    try: m, text = C.ask(k, model, [C.image_part(c['strip']), {'type': 'text', 'text': INSTRUCTIONS.format(A=c['A'], B=c['B'])}], 8000, effort)
    except Exception as e: print(c['id'], 'FAILED', type(e).__name__, str(e)[:200]); return None, {}
    if m.stop_reason != 'end_turn': print(c['id'], 'stopped:', m.stop_reason)
    return text, {'in': m.usage.input_tokens, 'out': m.usage.output_tokens}

def ask(name, model, effort=None):
    """Put every case not yet answered to a hosted model: Claude or an OpenAI model by its name, otherwise Gemini."""
    if model.startswith('claude'):
        import claude_ocr
        k, reply, workers = claude_ocr.client(), (lambda c, m, k: claude_reply(c, m, k, effort)), 6
    else:
        var, reply = ('OPENAI_API_KEY', openai_reply) if model.startswith('gpt') else ('GEMINI_API_KEY', gemini_reply)
        k, workers = os.environ.get(var), 1
        if not k: sys.exit('set ' + var)
    os.makedirs(ANSWERS, exist_ok=True); path = os.path.join(ANSWERS, name + '.json')
    asked = json.load(open(os.path.join(OUT, 'ask.json'), encoding='utf-8')); ids = {c['id'] for c in asked}
    done = {a['id']: a for a in json.load(open(path, encoding='utf-8')) if a['id'] in ids} if os.path.exists(path) else {}
    used = collections.Counter()
    todo = [c for c in asked if c['id'] not in done]
    pool = concurrent.futures.ThreadPoolExecutor(workers)
    for c, (text, usage) in zip(todo, pool.map(lambda c: reply(c, model, k), todo)):
        if text is None: continue
        used.update(usage)
        choice, said = parse(text); done[c['id']] = {'id': c['id'], 'choice': choice, 'text': said}
        json.dump(list(done.values()), open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(done)} answers in {path}' + (f"  (tokens: {used['in']} in, {used['out']} out)" if used else ''))

def score(verbose, first=None):
    cases = [c for c in json.load(open(CASES, encoding='utf-8')) if not first or any(n.startswith(first) for n in c['first_readings'])]
    if first: print(f'only the {len(cases)} cases that arise when a reading by "{first}" comes first')
    print(f"{'judge':22s} {'kind of case':15s} cases  right text after settling   chose first / second / neither / no answer")
    for f in sorted(os.listdir(ANSWERS)) if os.path.isdir(ANSWERS) else []:
        if not f.endswith('.json'): continue
        ans = {a['id']: a for a in json.load(open(os.path.join(ANSWERS, f), encoding='utf-8'))}
        tot = collections.defaultdict(collections.Counter); wrong = []
        for c in cases:
            a = ans.get(c['id']); t = tot[c['kind']]; t['n'] += 1
            if not a or a.get('choice') not in ('A', 'B', 'N'): t['none'] += 1; continue
            if a['choice'] == 'N':
                said = [key(w) for w in a.get('text', '').split() if key(w)]; t['neither'] += 1
            else:
                which = c['A_is'] if a['choice'] == 'A' else ('second' if c['A_is'] == 'first' else 'first')
                said = [key(w) for w in c[which]]; t[which] += 1
            if said == [key(w) for w in c['truth']]: t['ok'] += 1
            else: wrong.append((c, a))
        for kind in ('first right', 'second right', 'neither right'):
            t = tot[kind]
            if t['n']: print(f"{f[:-5]:22s} {kind:15s} {t['n']:5d}  {t['ok']:4d} ({t['ok'] / t['n'] * 100:5.1f}%)               {t['first']:5d} / {t['second']:5d} / {t['neither']:5d} / {t['none']:5d}")
        n = sum(t['n'] for t in tot.values()); ok = sum(t['ok'] for t in tot.values())
        print(f"{f[:-5]:22s} {'all':15s} {n:5d}  {ok:4d} ({ok / max(1, n) * 100:5.1f}%)")
        if verbose:
            for c, a in wrong:
                print(f"      {c['page']} {c['kind']}: printed {c['truth']}, first {c['first']}, second {c['second']} -> judge chose {a['choice']} {a.get('text', '')!r}")

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=('cases', 'ask', 'score')); ap.add_argument('name', nargs='?')
    ap.add_argument('--model', default='gemini-3.5-flash-lite'); ap.add_argument('-v', action='store_true')
    ap.add_argument('--effort', help='ask, Claude only: the default is the model\'s own (medium)')
    ap.add_argument('--first', help='score: only cases whose first reading starts with this name, e.g. claude'); a = ap.parse_args()
    if a.cmd == 'cases': build()
    elif a.cmd == 'ask': ask(a.name or a.model, a.model, a.effort)
    else: score(a.v, a.first)
