import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, cv2, tifffile
from PIL import Image
a = tifffile.imread('out/a/again.tif'); b = tifffile.imread('out/p2/again.tif')
def crop(m, x, y, r): x += 44; y -= 181; return (m[y-r:y+r, x-r:x+r] >> 8).astype(np.uint8)
rows = [np.hstack([cv2.resize(crop(m, x, y, r), (560, 560), interpolation=0) for m in (a, b)]) for x, y, r in ((2366, 638, 140), (1182, 6040, 100))]
Image.fromarray(np.vstack(rows)).save('p2-look.png'); s = b[6040-181-40:6040-181+40, 1182+44-40:1182+44+40].astype(int) - a[6040-181-40:6040-181+40, 1182+44-40:1182+44+40]; print('crumb 8, most red more', s[..., 0].max() / 257)
c = np.load('spot.npz'); g = {k: cv2.GaussianBlur(c[k].astype(np.float32), (0, 0), 1) for k in c.files}
for k, (dx, dy) in dict(chosen=(5, -8), second_read=(17, 3), remake=(5, -8)).items():
    f = g[k]; f = f - cv2.GaussianBlur(f, (0, 0), 8); t = f[200+dy-14:200+dy+14, 200+dx-14:200+dx+14]; q = cv2.matchTemplate(f[200+20:200+100, 200+20:200+100], t, cv2.TM_CCOEFF_NORMED); i = np.unravel_index(q.argmax(), q.shape); print(k, 'its spot is found again at', (i[1]+20+14-dx, i[0]+20+14-dy), 'px beside it, likeness', round(float(q.max()), 3))
    n = np.random.default_rng(1); o = []
    for _ in range(200): u, v = n.integers(-60, 60, 2); t2 = f[200+v-14:200+v+14, 200+u-14:200+u+14]; t2 = np.roll(t2, 9, 0)[::-1]; o.append(cv2.matchTemplate(f[220:300, 220:300], np.ascontiguousarray(t2), cv2.TM_CCOEFF_NORMED).max())
    print('   a turned patch of the same picture finds at most', round(float(np.max(o)), 3))
