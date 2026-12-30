"""How many patches of skin the lots of line 1.1 lie in: places linked when their middles are under 120 px apart. Coordinates alone, no picture. python -B patches.py LOTS.json NEAR.json"""
import json
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np


def patches(some, far=120):
    c = np.array([(p['box'][0] + p['box'][2] / 2, p['box'][1] + p['box'][3] / 2) for p in some])
    w = [p.get('window') for p in some]
    n, own = len(c), list(range(len(c)))
    for i in range(n):
        for j in range(i):
            if w[i] == w[j] and np.hypot(*(c[i] - c[j])) < far:
                a, b = own[i], own[j]; own = [b if q == a else q for q in own]
    return sorted((own.count(q) for q in set(own)), reverse=True)


def walk(v, name):
    if isinstance(v, dict):
        for k, q in v.items():
            walk(q, f'{name}.{k}')
    elif isinstance(v, list) and v:
        if isinstance(v[0], dict) and 'box' in v[0]:
            print(name, len(v), 'places, patches', patches(v), 'planes', sorted(p['pair'][0] for p in v if p.get('pair')), 'px from mends at least', sorted({p.get('away') for p in v if p.get('away') is not None}))
        elif isinstance(v[0], list):
            first = [q[0] for q in v if q and isinstance(q[0], dict)]
            if first:
                walk(first, name + ' (the first of each)')


for f in sys.argv[1:]:
    d = json.load(open(f)); print('==', list(d)[:12]); walk(d, f.split('-')[-1])
