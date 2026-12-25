"""arms.py OUT ZOOM SIZE ARMS x,y[,plane] [...]: places of the kept window, one row a place: A2, its master, the folds named in ARMS
(comma list, see folds.py), and the sharpest plane. All but A2 in the master's colours (fitted table) at one exposure a row."""
import sys, numpy as np, cv2, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crop, shots
out, z, s, arms = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].split(',')
F = {k: np.load(crop.O + 'fold-%s.npy' % k, mmap_mode='r') for k in arms}; rows = []
for p in sys.argv[5:]:
    v = list(map(int, p.split(','))); x, y = v[:2]; c, i, j = shots.cube(x, y, s, v[2:3] or None); d = shots.sharp(c); k = int(d.argmax()); g = crop.gain(x, y)
    r = [(crop.side('a', x, y, s, g), 'A2 %d,%d' % (x, y)), (crop.side('m', x, y, s, g), 'master')]
    r += [(crop.tone(shots.light(np.asarray(F[a][i:i + s, j:j + s])).reshape(s, s, 3), g), a) for a in arms] + [(crop.tone(c[k], g), 'plane %d' % (v[2] if len(v) > 2 else k))]
    ims = []
    for im, t in r: im = np.ascontiguousarray((crop.grow(im, z) * 255 + .5).astype(np.uint8)); crop.label(im, t); ims += [im, np.full((im.shape[0], 4, 3), 90, np.uint8)]
    rows += [np.hstack(ims), np.full((4, np.hstack(ims).shape[1], 3), 90, np.uint8)]
cv2.imwrite(out, np.vstack(rows)[..., ::-1]); print(out)
