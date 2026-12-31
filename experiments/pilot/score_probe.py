"""Score blind page transcriptions (one text file per page) against the hand-checked truth.

Usage: python score_probe.py [<name>=<dir> ...] [-v]
With no arguments it scores every folder under claude_probe/.
Each folder holds pageNNNN.txt: first line is the running header (dropped), superscript markers are written ^N.
Needs only readings.py and truth/; no page images or engine outputs.
"""
import os, sys, re, glob, collections, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readings import join_lines, key, truth_lines, TRUTH_LEAVES, HERE

MARK = re.compile(r'^(.*[A-Za-z][.,:;]?|:)(\d{1,2})$')
def split_markers(words):
    """Truth and classical engines write an in-text note marker as a digit glued to the word: above.1 -> above. ^1"""
    out = []
    for w in words:
        m = MARK.match(w)
        if m and not re.match(r'^[ivxlcIVXLC]+\.?$', m.group(1)):
            out += [m.group(1), '^' + m.group(2)]
        else:
            out.append(w)
    return out
def k2(t): return t if t.startswith('^') else key(t)

def probe_words(path):
    lines = [l.rstrip('\n') for l in open(path, encoding='utf-8')]
    lines = [l for l in lines if l.strip()][1:]          # drop running header
    out = []
    for w in join_lines(lines):
        # in-text marker glued to a word: above.^1 -> above. ^1 ; marker at the start of a note: ^1 -> 1 (as in truth)
        m = re.match(r'^(.+?)\^(\d{1,2})([.,;:]?)$', w)
        if m: out += [m.group(1) + m.group(3), '^' + m.group(2)]
        elif re.match(r'^\^\d{1,2}$', w): out.append(w[1:])
        else: out.append(w)
    return out

def wer(truth, hyp):
    a = [k2(t) for t in truth if k2(t)]; b = [k2(t) for t in hyp if k2(t)]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    S = D = I = 0; errs = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'replace':
            S += min(i2 - i1, j2 - j1); D += max(0, (i2 - i1) - (j2 - j1)); I += max(0, (j2 - j1) - (i2 - i1))
        elif op == 'delete': D += i2 - i1
        elif op == 'insert': I += j2 - j1
        if op != 'equal': errs.append((a[i1:i2], b[j1:j2]))
    M = sum(1 for t in a if t.startswith('^'))
    H = sum(sum(1 for t in a[blk.a:blk.a + blk.size] if t.startswith('^')) for blk in sm.get_matching_blocks())
    return len(a), S, D, I, M, H, errs

if __name__ == '__main__':
    verbose = '-v' in sys.argv
    args = [a for a in sys.argv[1:] if '=' in a]
    if not args:
        args = [f'{os.path.basename(d)}={d}' for d in sorted(glob.glob(os.path.join(HERE, 'claude_probe', '*'))) if os.path.isdir(d)]
    print(f"{'reader':22s} words  sub del ins  WER     markers found")
    for arg in args:
        name, d = arg.split('=', 1); c = collections.Counter(); errs_all = []
        for n in TRUTH_LEAVES:
            truth = split_markers(join_lines(truth_lines(n)))
            N, S, D, I, M, H, errs = wer(truth, probe_words(os.path.join(d, f'page{n:04d}.txt')))
            c['N'] += N; c['S'] += S; c['D'] += D; c['I'] += I; c['M'] += M; c['H'] += H
            errs_all += [(n, e) for e in errs]
        print(f"{name:22s} {c['N']:5d} {c['S']:4d} {c['D']:3d} {c['I']:3d}  {(c['S']+c['D']+c['I'])/c['N']*100:5.2f}%  {c['H']}/{c['M']}")
        if verbose:
            for n, (a, b) in errs_all: print(f'      leaf {n}: truth {a} -> read {b}')
