"""shots.py OUT ZOOM SIZE x,y[,plane] [...]: finished picture, master, master without switches, the window's own merge, and single
planes of the kept window, side by side. Planes: the one sharpest within SIZE / 4 of the middle (green, spread of a 5 px high pass over its
expected share of light noise), and those 3 before and after it. The planes are the placed shots as the merge takes them, in the
camera's colours; a 3 x 3 table fitted on the merge of the window against the master lays them in the master's colours."""
import os, sys, numpy as np, cv2
sys.path.insert(0, 'scripts'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench, crop
W = None


def window():
    global W
    if W is None: W = bench.Window(os.environ.get('FAULTS_WINDOW', 'G:/strehl-work/qf-scarabfaults/store/scarab')).wide
    return W


def light(a): return a.reshape(-1, 3) @ np.load(crop.O + 'win-colour.npy').astype(np.float32) / 15360


def cube(x, y, s, planes=None):
    """[plane, s, s, 3] in the master's light, and the numbers"""
    w = window(); x0, y0 = w.where(0, 0); h = s // 2; i, j = y - y0 - h, x - x0 - h
    assert i >= 0 and j >= 0 and i + s <= w.whole.shape[0] and j + s <= w.whole.shape[1], 'outside the window'
    ks = range(len(w.numbers)) if planes is None else planes
    return np.stack([light(np.asarray(w.planes[k][i:i + s, j:j + s], np.float32)).reshape(s, s, 3) for k in ks]), i, j


def sharp(c):
    """how much fine detail each plane holds in the middle half: the 98th percentile of |light less its 5 px mean| in green"""
    s = c.shape[1]; q = slice(s // 4, s - s // 4); g = np.maximum(c[..., 1], 0) + .004
    return np.array([np.percentile(np.abs(np.log2(p) - cv2.GaussianBlur(np.log2(p), (0, 0), 1.5))[q, q], 98) for p in g])


if __name__ == '__main__':
    out, z, s = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rows = []
    for p in sys.argv[4:]:
        v = list(map(int, p.split(','))); x, y = v[:2]; c, i, j = cube(x, y, s); d = sharp(c); k = v[2] if len(v) > 2 else int(d.argmax()); g = crop.gain(x, y)
        top = np.argsort(-d)[:6]; print(x, y, 'sharpest', [(int(q), round(float(d[q]), 3)) for q in top])
        r = [(crop.side(q, x, y, s, g), q) for q in 'amu'] + [(crop.tone(light(np.asarray(window().whole[i:i + s, j:j + s])).reshape(s, s, 3), g), 'merge')]
        r += [(crop.tone(c[q], g), 'plane %d' % q) for q in (k - 4, k - 2, k, k + 2, k + 4) if 0 <= q < len(c)]
        ims = []
        for im, t in r:
            im = np.ascontiguousarray((crop.grow(im, z) * 255 + .5).astype(np.uint8)); crop.label(im, '%s %d,%d' % (t, x, y) if t == 'a' else t); ims += [im, np.full((im.shape[0], 4, 3), 90, np.uint8)]
        while len(ims) < 18: ims.append(np.zeros_like(ims[len(ims) % 2]))
        rows += [np.hstack(ims), np.full((4, np.hstack(ims).shape[1], 3), 90, np.uint8)]
    cv2.imwrite(out, np.vstack(rows)[..., ::-1]); print(out)
