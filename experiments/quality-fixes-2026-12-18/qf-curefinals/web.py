"""Line 4. The two whole pictures at 2,546 px on the long side, sharpened as the owner's Web preset (amount .5, radius .8, threshold .016), old and new; what differs."""
from common import *
from view import pic, enc, dec
from PIL import Image
L = 2546
for s in ('beetle', 'scarab'):
    o = []
    for c in ('old', 'new'):
        a = pic(s, c); h, w = a.shape[:2]; k = L / max(h, w); size = (round(w * k), round(h * k)); v = np.empty((size[1], size[0], 3), np.float32)
        for i in range(3): p = np.empty((h, w), np.float32); p[:] = np.asarray(a[..., i]); v[..., i] = np.asarray(Image.fromarray(p, 'F').resize(size, Image.Resampling.BICUBIC)) / 65535
        v = np.clip(v, 0, 1); d = v - cv2.GaussianBlur(v, (0, 0), .8); v = np.clip(v + .5 * d * (np.abs(d) > .016), 0, 1); u = (v * 255 + .5).astype(np.uint8); o.append(u); cv2.imwrite(str(Z / ('web/%s-%s.png' % (s, c))), u[..., ::-1]); print(s, c, u.shape)
    a, b = (cv2.cvtColor(q.astype(np.float32) / 255, cv2.COLOR_RGB2LAB) for q in o); e = np.linalg.norm(a - b, axis=-1); m = o[0].max(-1) > 0; e8 = cv2.blur(e, (12, 12))
    print(s, 'colour distance over the animal: middle %.2f, 99 %% %.2f, 99.9 %% %.2f, largest %.1f; px over 5: %.3f %%, over 10: %d px; mean over 12 px squares, largest %.1f' % (np.median(e[m]), np.percentile(e[m], 99), np.percentile(e[m], 99.9), e.max(), 100 * (e > 5)[m].mean(), (e > 10).sum(), e8.max()))
    n, l, st, mid = cv2.connectedComponentsWithStats((e8 > 4).astype(np.uint8)); k = max(pic(s, 'old').shape[:2]) / L; P = sorted([(int(st[i, 4]), round(float(e8[l == i].max()), 1), int(mid[i][0] * k) - OFF[s][0], int(mid[i][1] * k) - OFF[s][1], int(mid[i][0]), int(mid[i][1])) for i in range(1, n)], key=lambda t: -t[1])[:12]; print(' largest places (px, distance, x, y, web x, y):', P); json.dump([(p[4], p[5]) for p in P], open(Z / ('web/%s.json' % s), 'w'))
