"""The forms on the true ground of the windows (replay).    python -B groundforms.py      (light; after ground.py master and choice.py)

Ground by the outline of the whole master, over 30 px from it (ground.py's way; the Cyphogastra's outline is made here the same way). DN of the green: mean, median, 99 %."""
import numpy as np
from scipy import ndimage as ndi

import choice
import fold
import ground

choice.light_only()


def outline(cell):
    hot = ndi.gaussian_filter(ground.dn(cell), 4) > 60
    n, h, w = 12, hot.shape[0] // 12, hot.shape[1] // 12
    b = hot[:h * n, :w * n].reshape(h, n, w, n).max((1, 3))
    b = ndi.binary_fill_holes(ndi.binary_closing(np.pad(b, 12), iterations=10)[12:-12, 12:-12])
    lab, _ = ndi.label(~b)
    e = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    return np.kron(ndi.distance_transform_edt(np.isin(lab, e[e > 0])) * n, np.ones((n, n))).astype(np.uint16)


far = {'be': np.load(ground.G / 'stage/ground-mask.npz')['far'], 'cy': outline('cy-plain')}
for tag in ('cyA', 'beP', 'beF'):
    fold.CUT.clear()
    S = fold.opened(tag)
    z = np.load(ground.G / ('stage/choice-%s-three.npz' % tag))
    m = np.zeros((2 * S.h, 2 * S.w), bool)
    m[80:-80, 80:-80] = far[tag[:2]][2 * S.y:2 * (S.y + S.h), 2 * S.x:2 * (S.x + S.w)][80:-80, 80:-80] > 30
    print(tag, 'ground px', m.sum())
    if m.sum() < 500:
        continue
    for n, v in {'engine, today': fold.picture(S.device(), 1), **{n: z[n] for n in z.files}}.items():
        print('  %-20s %5.2f %5.2f %5.1f' % (n, v[m].mean(), np.median(v[m]), np.percentile(v[m], 99)))
