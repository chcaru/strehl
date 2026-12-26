"""The blind judge's words, two arms at a time (best 1, worst -1, neither 0).    python -B pairs.py"""
import itertools

from fin import *

said = json.loads(pathlib.Path(__file__).with_name('judge-answers.json').read_text())
for name in SUBJECTS:
    key, c = json.loads((OUT / name / 'blind-key.json').read_text()), {}
    for n, (x, y, *cols) in enumerate(key, 1):
        v = said[name][str(n)]
        s = {a: ('ABC'[i] in v['best']) - ('ABC'[i] in v['worst']) for i, a in enumerate(cols)}
        for p in itertools.combinations(('today', 'rule, guard', 'rule, no layer'), 2):
            q = c.setdefault(p, [0, 0, 0])
            q[0 if s[p[0]] > s[p[1]] else 1 if s[p[1]] > s[p[0]] else 2] += 1
    print(name, '|'.join(' %s / %s: first better %d, second %d, alike %d ' % (*p, *q) for p, q in c.items()))
