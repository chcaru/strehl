"""My marks for blind11.py's sheet, written before the key: 3 natural, 2 between, 1 swollen, ringed, squared, torn or flat."""
import json, numpy as np
M = [3,2,2,3,3,2.5,2.5,3,1.5,1.5,2,1.5, 3,3,3,1.5,1,3,3,1.5,3,3,2.5,2.5, 2,1,3,2.5,1.5,1.5,3,3,2.5,2.5,3,3, 3,1,3,3,2.5,3,3,3,1,3,2,3, 3,2,3,3,1.5,2,3,2.5,2.5,3,1.5,2,
     2.5,2.5,3,3,3,3,3,1.5,3,3,3,1.5, 3,3,3,2,3,3,2.5,3,3,3,2.5,3, 3,3,2.5,3,3,2.5,3,3,1.5,1.5,3,1.5, 3,1.5,2.5,2.5,3,3,3,3,3,3,1.5,3, 3,3,3,1.5]
json.dump(M, open('blind11-answers.json', 'w'))
if __name__ == '__main__':
    K = json.load(open('../out/blind11-key.json')); N = ("today + layer", 'round 4 + ring', 'round 4 + ring, radius 8', 'both + ring'); T = np.zeros((len(K['places']), 4)); assert len(M) == len(K['shown'])
    for m, (p, a) in zip(M, K['shown']): T[p, a] = m
    kind = np.array([p[3] for p in K['places']])
    for k in ('thirteen', 'changed', 'glint'): s = kind == k; print('%-9s %2d places: points %s | both + ring against today + layer: better, same, worse %d %d %d; against round 4 + ring: %d %d %d; against radius 8: %d %d %d' % (k, s.sum(), {n: float(v) for n, v in zip(N, T[s].sum(0))}, *[x for a in (0, 1, 2) for x in ((T[s, 3] > T[s, a]).sum(), (T[s, 3] == T[s, a]).sum(), (T[s, 3] < T[s, a]).sum())]))
    print('all of', 3 * len(T), {n: float(v) for n, v in zip(N, T.sum(0))}); [print('  ', K['places'][p][0], K['places'][p][2] + (3584 if K['places'][p][0] == 'scarab' else 3072), K['places'][p][1] + (3916 if K['places'][p][0] == 'scarab' else 2560), K['places'][p][3], T[p].tolist()) for p in range(len(T))]
