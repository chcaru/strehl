"""look-shots.py OUT ZOOM SIZE x,y [...]: what `lost` gave for places outside the window (see ask-shots.py): A2, the master, then the shot
before the sharpest, the sharpest, and the one after, single shots as the call lays them on the master. Each shot
is brought to the master's middle value colour by colour, for the eye only."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crop
OUT = crop.O.replace('arr/', 'shots/'); o, z, s = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rows = []
for p in sys.argv[4:]:
    x, y = map(int, p.split(',')); f = OUT + '%d-%d.npz' % (x, y)
    if not os.path.exists(f): print(p, 'not there'); continue
    q = np.load(f); n = q['master'].shape[0]; a = (n - s) // 2; g = crop.gain(x, y); ims = []
    r = [(crop.side('a', x, y, s, g), 'A2 %d,%d' % (x, y)), (crop.side('m', x, y, s, g), 'master')]
    C = np.load(crop.O + 'win-colour.npy').astype(np.float32); lit = {k: q[k].reshape(-1, 3) @ C / 15360 for k in ('before', 'shot', 'after')}
    ratio = {k: np.median(q['master'], (0, 1)) / np.maximum(np.median(v, 0), 1e-6) for k, v in lit.items()}
    r += [(crop.tone(lit[k].reshape(n, n, 3)[a:a + s, a:a + s] * ratio[k], g), k + ' %s' % (q['sharp'] if k == 'shot' else '')) for k in ('before', 'shot', 'after')]
    for im, t in r: im = np.ascontiguousarray((crop.grow(im, z) * 255 + .5).astype(np.uint8)); crop.label(im, t); ims += [im, np.full((im.shape[0], 4, 3), 90, np.uint8)]
    rows += [np.hstack(ims), np.full((4, np.hstack(ims).shape[1], 3), 90, np.uint8)]
cv2.imwrite(o, np.vstack(rows)[..., ::-1]); print(o)
