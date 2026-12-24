"""Known inputs through referee.judge: a plane in place of the master (must read 1), slipped, blurred, sharpened, noisier, a mean of planes, and edges added. python -B referee-check.py <kept windows folder>"""
import pathlib
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, shift

from referee import judge

z = [np.load(f) for f in sorted(pathlib.Path(sys.argv[1]).glob('plane-*.npz'))]
n0 = int(sorted(pathlib.Path(sys.argv[1]).glob('plane-*.npz'))[0].stem[6:])
for q in range(z[0]['w'].shape[0]):
    P = {n0 + i: v['w'][q] for i, v in enumerate(z)}
    A = judge(P, {})['planes'][0]
    B = P[A + 1].astype(np.float64)
    near = [P[i] for i in range(A - 3, A + 5) if i in P]
    e = B.copy()
    e[:, e.shape[1] // 2:] *= 1.3
    rng = np.random.default_rng(1)
    spikes = np.where(rng.random(B.shape) < .02, B * 1.8, gaussian_filter(B, 3))
    v = {'plane B (a copy)': B, 'plane A + 2': P[A + 2], 'mean of 8': np.mean(near, 0), 'mean of all': np.mean(list(P.values()), 0), 'moved .25 px': shift(B, (0, .25), order=3),
         'moved .5 px': shift(B, (0, .5), order=3), 'moved 1 px': shift(B, (0, 1), order=3), 'moved 3 px': shift(B, (0, 3), order=3), 'moved 5 px': shift(B, (0, 5), order=3), 'blur .5': gaussian_filter(B, .5),
         'blur 1': gaussian_filter(B, 1), 'sharpened': B + (B - gaussian_filter(B, 1)), 'mean of 8, sharpened': 2 * np.mean(near, 0) - gaussian_filter(np.mean(near, 0), 1), 'a step of 30 %': e,
         'noise as strong as the grain': B * (1 + rng.standard_normal(B.shape) * .2), 'flat with random spikes': spikes, 'flat': np.full_like(B, B.mean())}
    o = judge(P, v)
    print('place %d: pair %d, r(A,B) %.2f, over chance %s, copy %.2f, cannot judge: %s' % (q, A, o['r_pair'], o['over_chance'], o['copy'], o['cannot_judge']))
    print('   kept/alike: ' + '; '.join('%s %.2f/%.2f' % (n, o['kept'][n], o['alike'][n]) for n in v))
    # no plane is sharp: only the planes 20 and more away from the pair are left
    for side, U in (('20 and more before', {i: p for i, p in P.items() if i <= A - 20}), ('20 and more after', {i: p for i, p in P.items() if i >= A + 21})):
        if len(U) > 6:
            t = judge(U, {'mean of 8': np.mean(near, 0)})
            print('   only planes %s it: grain %.2f %% (with all planes %.2f), r(A,B) %.2f, %s; the true mean of 8 reads %.2f/%.2f' % (
                side, t['grain_percent'], o['grain_percent'], t['r_pair'], 'CANNOT JUDGE: ' + t['cannot_judge'] if t['cannot_judge'] else 'it JUDGES, and is fooled', t['kept']['mean of 8'], t['alike']['mean of 8']))
