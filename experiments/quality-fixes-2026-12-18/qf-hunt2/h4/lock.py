"""The lattice test over a whole picture. python lock.py <kind> <subject> [least]: kinds as in scan.py, and 'whole' (the
window's merge before the glint layer and the restoration), 'plane:<k>'. Prints the places locked to the lattice and, as
the count expected by chance, the places of the opposite sign. Saves <kind>-<subject>-k.npy (rank, x, y, px, box, colour, mode)."""
import sys

import lines as L
from lines import mat
from scan import OUT, reader, tiles
import numpy as np


def go(kind, s, leasts=(1.5, 2., 3., 4.)):
    if kind.startswith('arm:'):                                   # arm:<name>:<stops>, the finished window in linear light
        big = mat._window(s).whole if kind[4:9] == 'whole' else mat.finished(s, kind.split(':')[1])
        M = np.array(mat.MATRIX[s], 'f4').T / mat.WHITE if kind[4:9] == 'whole' else np.eye(3, dtype='f4')
        (H, W), (X, Y), st = big.shape[:2], mat.corner(s), float(kind.split(':')[2])
        read = lambda x, y, w, h: L.codes((np.array(big[y:y + h, x:x + w], 'f4') @ M), st)
    elif kind == 'whole' or kind.startswith('plane'):
        big = np.asarray(mat._window(s).whole if kind == "whole" else mat.plane(s, int(kind[5:])))
        M = np.array(mat.MATRIX[s], 'f4').T
        (H, W), (X, Y) = big.shape[:2], mat.corner(s)
        M = np.array(mat.MATRIX[s], "f4").T
        read = lambda x, y, w, h: L.codes((np.array(big[y:y + h, x:x + w], 'f4') / mat.WHITE) @ M)
    else:
        (H, W), (X, Y), read = reader(kind, s)
    P, n = [], {t: [0, 0, 0, 0] for t in leasts}
    lit = 0
    for x, y, x0, y0, w, h, in_ in tiles(H, W):
        a = read(x0, y0, w, h)
        light = (a[..., 1] > 12)[in_]
        lit += int(light.sum())
        if light.mean() < .001:
            continue
        u, d, what = L.locked(a, x0 + X, y0 + Y)
        for t in leasts:
            for i, v in enumerate((u, d)):
                q = (np.where(v >= t, v, 0)[in_]).astype('f4')
                p = L.places(q, 4, 12)
                n[t][i] += len(p)
                n[t][i + 2] += int((q > 0).sum())
                if i == 0 and t == leasts[1]:
                    for r in p:
                        j, k = int(r[2]) + in_[0].start, int(r[1]) + in_[1].start
                        P.append((r[0], r[1] + x + X, r[2] + y + Y, r[3], r[4] + x + X, r[5] + y + Y, *r[6:], what[j, k] // 3, what[j, k] % 3))
    np.save(OUT / f'{kind.replace(":", "_")}-{s}-k.npy', np.array(sorted(P, reverse=True), 'f8'))
    print(kind, s, 'lit', lit, ' '.join(f'| >={t}: {v[0]} places {v[2]} px, chance {v[1]}, {v[3]} px' for t, v in n.items()), flush=True)


if __name__ == '__main__':
    mat.guard()
    for q in sys.argv[1:]:
        go(*q.rsplit('-', 1))
