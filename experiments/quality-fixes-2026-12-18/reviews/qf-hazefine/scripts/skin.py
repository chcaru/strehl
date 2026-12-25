"""Foreign light over all skin of the windows the lane did not fold, for pass line 3.    python -B skin.py > ../tables/skin.txt      (light; after read.py)
Skin: every px 32 in from the edge where the sharp pair's own light is over 5 DN. 'any row': the same share with every px 32 in. The limit is the first judge's: over the brightest of the 17
planes round the pair by 20 % and 3 DN. 'level' is the same share against that brightest plane, but only where it is over 30 DN, so the 3 DN margin plays no part."""
import json
import cv2
import numpy as np
import sys
sys.argv[1:] = []
import read as r      # noqa: E402
G = lambda v: cv2.GaussianBlur(v.astype(np.float32), (0, 0), 1.5, borderType=cv2.BORDER_REPLICATE)      # noqa: E731
for t in ('weevil0', 'close0', 'dfly2', 'dfly0'):
    d, f = r.FOLDS[t]
    w, h = json.load(open(d / 'window.json'))['rect'][2:]
    z = np.load(r.MINE / 'out' / ('hold-%s.npz' % t))
    top, A = z['top'], z['A']
    e = np.zeros(top.shape, bool)
    e[32:-32, 32:-32] = True
    v = {a: G(r.fold.picture(np.fromfile((f % a) + '/light-card.f32', '<f4').reshape(12, h, w), 1)) for a in ('off', 'old', 'new')}
    o = {a: q > np.maximum(1.2 * top, top + 3) for a, q in v.items()}
    s = e & (G(A) > 5)
    j = np.kron(z['ok'], np.ones((48, 48), bool))
    j = np.pad(j, ((0, top.shape[0] - j.shape[0]), (0, top.shape[1] - j.shape[1])))
    print('%s: %d px of skin' % (t, s.sum()))
    for n, m in (('all skin', s), ('any row', e), ('judged cells', j), ('level', s & (top > 30))):
        a = [100 * o[k][m].mean() for k in ('off', 'old', 'new')]
        print('   %-13s without the rule %.3f %% | size 2 %.3f %% | size 1 %.3f %% | change %+.3f points, %+.1f %% of the share | px new %d, gone %d' % (
            n, *a, a[2] - a[1], 100 * (a[2] / a[1] - 1), (o['new'] & ~o['old'] & m).sum(), (o['old'] & ~o['new'] & m).sum()))
