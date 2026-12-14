"""Review, night 5: are the 12 noise-dominated flat tiles (chosen on the 1 s pair) noise-dominated in the 3.2 s
pair too? Shared over half-difference power, C/N, green, per band, for (A2-nr, A3-nr) and (B2-nr, B3-nr); a long
arm carrying structure there would make its own power read high."""
import json, sys
import numpy as np
sys.path.insert(0, '.')
import n5_measure as N
M = N.M
tl, cls = N.classes()
idx = np.where(cls['flat'])[0]
for a, b in (('A2-nr', 'A3-nr'), ('B2-nr', 'B3-nr'), ('A2-nr', 'B2-nr')):
    A = np.asarray(M.tiles(a)[idx], np.float64); B = np.asarray(M.tiles(b)[idx], np.float64)
    C = M.cross(A, B); OA, OB = M.own_power(A), M.own_power(B)
    for k in ('B1', 'B2', 'B3'):
        Nh = 0.5 * (OA[k] + OB[k]) - C[k]
        print('%s, %s  %s  C/N green per tile: %s' % (a, b, k, ' '.join('%.2f' % v for v in (C[k][:, 1] / Nh[:, 1]))))
print('levels (green):', ' '.join('%.4f' % tl[i]['level'][1] for i in idx), ' places:', [(tl[i]['y'], tl[i]['x']) for i in idx])
