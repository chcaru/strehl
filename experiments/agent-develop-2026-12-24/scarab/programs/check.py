"""check.py: looks at the finished FILES. Crop sheets beside the bar, and the numbers. Places are upright (row, column) of the master."""
import numpy as np, cv2, tifffile, json
from PIL import Image
from place import D
import hands
from make import frame
Image.MAX_IMAGE_PIXELS = None
fy, _, fx, _ = frame(); py, px = hands.PORTRAIT[0], hands.PORTRAIT[2]
J = {n: np.asarray(Image.open(D + 'out/scarab-%s.jpg' % n)) for n in ('bar', 'A', 'B', 'C')}
PLACES = dict(claws=(8480, 2960), flash=(3700, 3050), skin=(1330, 3050), edge=(5200, 4300), eye=(1380, 2450), blueleg=(7700, 2050), rim=(5900, 1950), foreleg=(1150, 1700))


def cut(n, y, x, s):
    oy, ox = (py, px) if n == 'C' else (fy, fx); im = J[n]; a, b = y - oy, x - ox
    if a < 0 or b < 0 or a + s > im.shape[0] or b + s > im.shape[1]: return np.full((s, s, 3), 40, np.uint8)
    return im[a:a + s, b:b + s]


def sheet(out, names, places, s, z=1):
    rows = []
    for k in places:
        y, x = PLACES[k]; r = np.hstack([np.pad(cv2.resize(cut(n, y, x, s), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST), ((0, 4), (0, 4), (0, 0)), constant_values=70) for n in names])
        for i, n in enumerate(names): cv2.putText(r, '%s  %s %d,%d' % (n, k, y, x), (8 + i * (s * z + 4), 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
        rows.append(r)
    Image.fromarray(np.vstack(rows)).save(D + 'look/' + out, quality=93, subsampling=0)


sheet('crops-1.jpg', ['bar', 'A', 'B'], ['claws', 'flash', 'skin', 'edge'], 400)
sheet('crops-2.jpg', ['bar', 'A', 'B'], ['eye', 'blueleg', 'rim', 'foreleg'], 400)
sheet('crops-c.jpg', ['bar', 'C'], ['skin', 'eye', 'foreleg'], 400)
PLACES['net'] = (3820, 3250); sheet('crop-4x.jpg', ['bar', 'A', 'B'], ['net'], 130, 4)
s = [np.asarray(Image.open(D + 'out/scarab-%s-2400.jpg' % n).resize((880, 1201), Image.LANCZOS)) for n in ('bar', 'A', 'B')]; Image.fromarray(np.hstack(s)).save(D + 'look/whole.jpg', quality=92)

lin = lambda v: np.where(v < .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
body = np.load(D + 'body.npy'); al = np.load(D + 'alpha.npy'); far = cv2.erode((al == 0).astype(np.uint8), np.ones((9, 9), np.uint8)); y0, y1, x0, x1 = frame(); H, W = body.shape; R = {}
for n in J:
    t = tifffile.imread(D + 'out/scarab-%s.tif' % n)
    f = hands.PORTRAIT if n == 'C' else (max(y0, 0), min(y1, H), max(x0, 0), min(x1, W)); o = (py, px) if n == 'C' else (fy, fx)
    q = t[f[0] - o[0]:f[1] - o[0], f[2] - o[1]:f[3] - o[1]]; b = body[f[0]:f[1], f[2]:f[3]] > 0; g = far[f[0]:f[1], f[2]:f[3]] > 0; mx = q.max(-1); d = {}
    d['ground exactly 0, %'] = 100 * float((mx[g] == 0).mean()); d['ground largest value of 255'] = float(mx[g].max() / 257)
    d['ground in the JPEG, largest'] = int(J[n][:q.shape[0] + 0][f[0] - o[0]:f[1] - o[0], f[2] - o[1]:f[3] - o[1]][g].max())
    v = lin(q[b][::7].astype(np.float32) / 65535); Y = v @ np.array([.2126, .7152, .0722]); d["animal's median L*"] = float(116 * np.cbrt(np.median(Y)) - 16)
    d['a channel at 254.5 or more, %'] = 100 * float((mx[b] >= 65407).mean()); d['white (all three), %'] = 100 * float((q[b].min(-1) >= 65407).mean())
    if n != 'C':                                       # the brightest mirrors: the same places for all, chosen on the MASTER: norm over .6 smoothed 6 px, on the wing cases
        P = [(3700, 3050), (4000, 2900), (5000, 3050), (3000, 2700)]; sd, lv = [], []
        up = np.load(D + 'up.npy', mmap_mode='r')
        for r, c in P:
            m = np.asarray(up[r:r + 400, c:c + 400]).max(-1); hot = cv2.GaussianBlur(m, (0, 0), 4) > np.percentile(cv2.GaussianBlur(m, (0, 0), 4), 85)
            w = lin(t[r - fy:r - fy + 400, c - fx:c - fx + 400].astype(np.float32) / 65535); L = 116 * np.cbrt(np.maximum(w @ np.array([.2126, .7152, .0722]), 1e-6)) - 16; L = L.astype(np.float32)
            sd.append((L - cv2.GaussianBlur(L, (0, 0), 6))[hot].std()); q8 = t[r - fy:r - fy + 400, c - fx:c - fx + 400][hot] >> 8; lv.append(100 * float((q8.max(-1) >= 254).mean()))
        d['relief in the brightest gold, L* sd'] = float(np.mean(sd)); d['  of it with a channel at 254+, %'] = float(np.mean(lv))
    R[n] = d; del t
for k in R['A']: print('%-38s' % k, *['%s %9.3f ' % (n, R[n][k]) if k in R[n] else '' for n in R])
dr = np.load(D + 'drawn.npy'); print('filled, %% of the animal: %.3f; inside the portrait: %.3f' % (100 * dr[body > 0].mean(), 100 * dr[py:hands.PORTRAIT[1], px:hands.PORTRAIT[3]][body[py:hands.PORTRAIT[1], px:hands.PORTRAIT[3]] > 0].mean()))
json.dump(R, open(D + 'numbers.json', 'w'), indent=1)
