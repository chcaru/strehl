"""Blind decks on finished windows (camera's colours, DN): python -B decks.py <window> <old> <new>. Two copies: one for a fresh reader, unread."""
from rv import *
import shutil
name, old, new = sys.argv[1:4]
w = inner(name); d = np.load(R / 'out' / f'pairs-{name}.npz'); g = Grid(name)
back = np.load(R / 'out' / 'back-scarab.npy'); a, b = (np.maximum(np.load(R / 'out' / f'{name}-master-{q}.npy') @ back, 0) for q in (old, new))
real = (d['best'] > .5) & (d['alike'] > .9) & (d['rim'] < .25); i = np.arange(g.n); filled = np.maximum(d['clip'][d['pair'], i], d['clip'][d['pair'] + 1, i])
KNOWN = [(3140, 2690), (3140, 2740), (4060, 2600), (3340, 2540), (3340, 2620), (3140, 1580), (3180, 1600), (4020, 2460)]
low = np.array([np.median(q) for q in d['p_a'][:, 12:52, 12:52]])
r = np.random.default_rng([ord(c) for c in name + old + new]); picked = []
for why, which in (('dense glints', real & (filled > .05)), ('dark skin with drawing', real & (filled == 0) & (low < np.median(low[real])))):
    n = 0
    for c in r.permutation(np.flatnonzero(which)):
        p = int(g.X[c]), int(g.Y[c])
        if n < 6 and all(max(abs(p[0] - x), abs(p[1] - y)) >= 120 for x, y in KNOWN + [q for _, q in picked]):
            picked.append((why, p)); n += 1
out = R / 'decks' / f'{name}-{old}-{new}'; out.parent.mkdir(exist_ok=True)
D = bench.judge(out, {old: a, new: b}, shots=w, picked=picked, seen=KNOWN, many={'by lot': 10, 'largest': 6, 'flat dark': 4, 'the ground': 2}, checks=3)
shutil.copytree(out, R / 'decks' / f'{name}-{old}-{new}-UNREAD-for-a-fresh-reader')
print(name, old, new, D.cards, 'cards; picked', len(picked))
