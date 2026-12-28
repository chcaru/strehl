"""Point 3 on the one kept window whose recipe is the chosen master's (scarab-3): its own merge laid in, bare and through finish. And the glint under the haze rule."""
from base import *
t = through('green-scarab-a2', on=stack(os.environ['NEAR_MASTER'])); R = 40
for (x, y) in ((3885, 1952), (3700, 1800), (4000, 2200)):
    w = window(KEPT / SCARAB[2], at=(x, y), size=300); out = {}
    for name, l in (('w.whole', w.whole), ('finish(w, light=w.whole)', finish(w, light=w.whole, filled_by=w.build))):
        v = t.lay((w, l, (x, y, R))); out[name] = v; d = np.abs(v.codes.astype(np.int32) - t.codes).max(-1) / 257.
        i, j = np.indices(d.shape, sparse=True); on = np.hypot(i + t.corner[1] - y, j + t.corner[0] - x) < R
        print(x, y, name, f'differ {int((d > 0).sum())}, over 1 step {int((d > 1).sum())}, over 4 {int((d > 4).sum())}, most {d.max():.1f}, middle inside {np.median(d[on]):.2f}', flush=True)
