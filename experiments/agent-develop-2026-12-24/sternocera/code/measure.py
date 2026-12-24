"""Numbers on the files as handed over, opened again (TIFF, and the full JPEG for the ground). python numbers.py"""
import cv2, numpy as np, tifffile, json
from see import dec, load
from where import D, W
m = cv2.resize(np.load(D + 'mask4.npy'), (6336, 9504), interpolation=cv2.INTER_NEAREST).astype(np.uint8)
far = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (101, 101))) == 0
q = np.load(D + 'quarter.npy'); s = cv2.GaussianBlur(q.max(-1), (0, 0), 3)
mir = cv2.resize(((s > 2048) & (np.load(D + 'mask4.npy') > .5)).astype(np.uint8), (6336, 9504), interpolation=cv2.INTER_NEAREST) > 0
skin = (m > 0) & ~mir
print('ground far from the animal: %.1f %% of the frame; mirror: %.2f %% of the animal' % (100 * far.mean(), 100 * mir.sum() / m.sum()))
def L(a):
    y = dec(a.astype(np.float32) / 65535) @ np.array([.2126, .7152, .0722], np.float32)
    return np.where(y > .008856, 116 * np.cbrt(y) - 16, 903.3 * y)
def ground(a): v = a.max(-1)[far]; return 100 * (v == 0).mean(), v.max()
res = {}
for f, j in (('bar-b1', 'bar'), ('a1', 'a-tone-only'), ('b1', 'b-showpiece'), ('c1', 'c-full-light')):
    a = tifffile.imread(f + '.tiff'); z, x = ground(a); l = np.concatenate([L(a[i:i + 500]) for i in range(0, 9504, 500)])
    an = m > 0; M = l[mir]; jz, jx = ground(load('out/' + j + '.jpg'))
    lo = l - cv2.GaussianBlur(l, (0, 0), 12); r = dict(zero=z, largest=x / 257, jpeg_zero=jz, jpeg_largest=int(jx), median=float(np.median(l[an])), p10=float(np.percentile(l[an], 10)),
        black=100 * float((l[an] < 1).mean()), burnt=100 * float((a.min(-1)[an] > .98 * 65535).mean()), onech=100 * float((a.max(-1)[an] > .996 * 65535).mean()),
        mir_med=float(np.median(M)), mir_90=float(np.percentile(M, 95) - np.percentile(M, 5)), mir_fine=float(lo[mir].std()), mir_burnt=100 * float((a.min(-1)[mir] > .98 * 65535).mean()))
    res[j] = r; print(j, {k: round(v, 3) for k, v in r.items()}, flush=True)
