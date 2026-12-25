"""My marks, written down before the key was opened: 3 natural, 2 between, 1 swollen, ringed, squared, torn or flat; crops with coloured, dark or stray px named. Then the key."""
import json, numpy as np
M = [3,3,2.5,2,3,2.5,3,2,2,3,3,1, 3,3,2,3,3,3,3,3,3,3,3,1, 3,1.5,3,3,2.5,3,3,3,3,1,1.5,2.5, 3,3,3,2,3,3,3,3,3,3,1.5,2, 1.5,3,1,3,1.5,3,2,3,3,3,3,2.5, 2.5,3,3,3,2.5,2,1,3,2.5,3,3,1, 3,1,2.5,3,3,2.5,1,3,3,3,3,2.5,
     2.5,2.5,1.5,3,1,1,1,3,2.5,1,2.5,1, 2,3,3,3,3,3,3,1,1,2.5,2,3, 3,3,2,1.5,3,1,1,3,2,3,3,2.5, 1,2,1,3,1.5,3,1,3,2,1.5,3,1]
PX = {51: 'magenta px', 60: 'dark px at the rim', 74: 'magenta px', 94: 'magenta px', 116: 'magenta and dark px on the edge', 119: 'dark blue px at the rim', 65: 'stray thin yellow line', 32: 'dark px in the rim', 40: 'green and dark px on the edge', 84: 'dark px'}
json.dump(dict(marks=M, px=PX), open('blind10-answers.json', 'w'))
if __name__ == '__main__':
    K = json.load(open('../out/blind10-key.json')); N = ('sharp plane', 'today', 'round 4', 'form'); T = np.zeros((len(K['places']), 4)); assert len(M) == len(K['shown'])
    for m, (p, a) in zip(M, K['shown']): T[p, a] = m
    kind = np.array([p[4] for p in K['places']])
    for k in ('thirteen', 'glint', 'hair', 'plain'): s = kind == k; print('%-9s %2d places: points %s | form against today: better %d, same %d, worse %d; against round 4: %d, %d, %d; against the sharp plane: %d, %d, %d' % (k, s.sum(), dict(zip(N, T[s].sum(0))), *[f(T[s, 3], T[s, a]) for a in (1, 2, 0) for f in (lambda x, y: (x > y).sum(), lambda x, y: (x == y).sum(), lambda x, y: (x < y).sum())]))
    print('all', dict(zip(N, T.sum(0)))); print('px named:', [(i, N[K['shown'][i][1]], K['places'][K['shown'][i][0]][:3], t) for i, t in PX.items()]); print('form worse than today or round 4:', [(K['places'][p], T[p].tolist()) for p in range(len(T)) if T[p, 3] < max(T[p, 1:3])])
