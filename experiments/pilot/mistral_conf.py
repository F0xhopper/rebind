"""Do Mistral's word confidence scores point at the words it got wrong? Set 2, h1-h4 (London 1757).

  python mistral_conf.py [-v]

For each word Mistral wrote in place of the printed word, look up the confidence it gave that word, then
count how many wrong words, and how many words in all, fall under each threshold.
"""
import json, os, sys, difflib, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_vlm as V
from readings import join_lines, key, DATA

verbose = '-v' in sys.argv; TH = (0.5, 0.8, 0.9, 0.95, 0.99)
wrong = collections.Counter(); allw = collections.Counter(); n_wrong = n_all = 0
for h, page in V.HARD.items():
    r = json.load(open(os.path.join(DATA, 'vlm_mistral', page + '.json'), encoding='utf-8'))
    scores = r['pages'][0]['confidence_scores']['word_confidence_scores']
    byk = collections.defaultdict(list)
    for x in scores:
        byk[key(x['text'].strip())].append(x['confidence']); n_all += 1
        for t in TH: allw[t] += x['confidence'] < t
    tl = [l for l in open(os.path.join(HERE, 'hard', 'truth', h + '.txt'), encoding='utf-8').read().split('\n') if l.strip()]
    head, foot = tl[0].split(), ' '.join(tl[-V.FOOT[h]:]).split()
    truth = [w for w in join_lines(tl[1:-V.FOOT[h]]) if key(w)]
    hyp = [w for w in V.drop_tail(V.drop_lead(join_lines(V.read('mistral', page)), head), foot) if key(w)]
    sm = difflib.SequenceMatcher(None, [key(t) for t in truth], [key(t) for t in hyp], autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'replace': continue
        for t, y in zip(truth[i1:i2], hyp[j1:j2]):
            c = byk.get(key(y))
            if not c: continue            # a word the scorer joined or split differently from Mistral's own word list
            n_wrong += 1
            for th in TH: wrong[th] += min(c) < th
            if verbose: print(f'   {h} {t:16s} -> {y:16s} {min(c):.3f}')
print(f'wrong words matched to a confidence score: {n_wrong};  all words on the four pages: {n_all}')
print('threshold   wrong words under it   all words under it')
for t in TH: print(f'  {t:4.2f}      {wrong[t]:3d} of {n_wrong}             {allw[t]:3d} of {n_all}')
