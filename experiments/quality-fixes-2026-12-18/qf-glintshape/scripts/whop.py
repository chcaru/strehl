"""Marks for blindp.py's sheet, written before the key was opened: 3 natural, 2 between, 1 swollen, ringed, squared, torn or flat."""
import json, numpy as np; from common import OUT
M = [2.5,1,3,2,2,2.5,2.5,3,3,2,2,1.5, 3,3,3,3,3,3,2.5,3,3,3,3,2.5, 3,2.5,3,3,3,3,3,3,3,3,3,1.5, 3,3,3,3,3,2.5,3,2,3,1.5,3,3, 2.5,1.5,1,2.5,1.5,3,1,3,1.5,3,3,1.5,
     3,3,1.5,3,1,3,2.5,2.5,3,3,3,3, 3,3,3,1.5,1.5,2.5,2.5,1.5,1,2.5,1.5,2, 3,3,2.5,1.5,3,2,2.5,3,3,3,3,3, 1,3,3,3,3,3,3,1.5,3,3,1.5,3, 3,3,3,2.5]
json.dump(M, open('../round-2/blind-marks.json', 'w'))
if __name__ == '__main__':
    K = json.load(open(OUT / 'blind2/key.json')); json.dump(K, open('../round-2/blind-key.json', 'w')); N = ('today + layer', 'round 4 + ring, radius 8', 'the pair, no layer', 'the pair + layer'); T = np.zeros((len(K['places']), 4)); assert len(M) == len(K['shown'])
    for m, (p, a) in zip(M, K['shown']): T[p, a] = m
    kind = np.array([p[3] for p in K['places']]); f = lambda s, a, b: '%d %d %d' % ((T[s, a] > T[s, b]).sum(), (T[s, a] == T[s, b]).sum(), (T[s, a] < T[s, b]).sum())
    for k in ('thirteen', 'changed', 'glint', 'all'): s = kind == k if k != 'all' else kind != ''; print('%-9s %2d places of 3 points: %s | the pair, no layer, better same worse than today + layer: %s; than radius 8: %s | the pair + layer than radius 8: %s' % (k, s.sum(), dict(zip(N, T[s].sum(0).tolist())), f(s, 2, 0), f(s, 2, 1), f(s, 3, 1)))
    for p in range(len(T)): print('  ', K['places'][p][0], K['places'][p][2] + (3584 if K['places'][p][0] == 'scarab' else 3072), K['places'][p][1] + (3916 if K['places'][p][0] == 'scarab' else 2560), K['places'][p][3], T[p].tolist())
