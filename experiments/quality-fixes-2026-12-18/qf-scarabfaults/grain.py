"""grain.py ARM,ARM,...: how much of a plane's fine texture each fold keeps. In the kept window's own 800 px, in tiles of 16 px, the plane
that the broad bands (levels 3 to 5) choose there is taken as the truth; the spread of log green less its blur (sigma 1.5) in the fold is
divided by the same spread in that plane. Tiles with a glint (a pixel over 6 times the tile's middle) are counted apart.
It is fooled upward by any made-up fine mark (a comb, a mesh) and by noise; so it is read together with the crops. A plane
of the right depth put through the same sum gives 1 by definition, the same plane blurred (sigma 1.5) is the control that must fall."""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crop, shots
T = 16; w = shots.window(); I, J = 4300 - 3916, 4200 - 3584
D = np.median(np.stack([np.load(crop.O + 'win-%d.npy' % l, mmap_mode='r')[I:I + 800, J:J + 800] for l in (3, 4, 5)]), 0).astype(int)
F = {a: np.load(crop.O + 'fold-%s.npy' % a, mmap_mode='r')[I:I + 800, J:J + 800, 1] for a in sys.argv[1].split(',')}


def spread(g):
    g = np.log2(np.maximum(g, 0) + 60.); return (g - cv2.GaussianBlur(g, (0, 0), 1.5))[8:-8, 8:-8].std()


R, G = [], []
for i in range(8, 800 - T - 8, T):
    for j in range(8, 800 - T - 8, T):
        k = int(np.bincount(D[i:i + T, j:j + T].ravel()).argmax()); q = np.asarray(w.planes[k][I + i - 8:I + i + T + 8, J + j - 8:J + j + T + 8, 1], np.float32)
        t = spread(q); m = q[8:-8, 8:-8]; G.append(m.max() > 6 * max(np.median(m), 60))
        R.append([spread(f[i - 8:i + T + 8, j - 8:j + T + 8].astype(np.float32)) / t for f in F.values()] + [spread(cv2.GaussianBlur(q, (0, 0), 1.5)) / t])
R, G = np.array(R), np.array(G); print('tiles', len(R), 'with a glint', G.sum())
for n, r in zip(list(F) + ['control: that plane blurred'], R.T): print('%-28s plain skin: middle %.2f, share of tiles under half %.3f | near glints: middle %.2f, over twice %.3f' % (n, np.median(r[~G]), (r[~G] < .5).mean(), np.median(r[G]), (r[G] > 2).mean()))
