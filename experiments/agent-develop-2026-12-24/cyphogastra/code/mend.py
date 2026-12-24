"""python mend.py harsh.tiff crossed.tiff out.tiff : the mix with its detail put back.
Three layers of lightness (L*): broad (over 12 px), middle (3 to 12 px: pits, rims, hair roots), fine (under 3 px: hairs, grain).
Broad light and colour: the mix as it was (mix-map.npy) on shield and wing cases; on head, legs and thighs three quarters crossed (its colour a third), for there the harsh development was dark. The eyes stay harsh.
Middle and fine: from whichever picture shows more of it round each place; where the broad light is crossed the detail is too, so no glitter of the harsh light lies on the deep blue. A hair on
head and legs brings its own colour; on shield and wing cases the colour stays the mix's own."""
import cv2, sys, numpy as np, tifffile
from grade import into
from hand import EYES, TRUNK
from reg import warp
from see import dec, enc
from where import W
cv2.setNumThreads(4); G = lambda m, s: cv2.GaussianBlur(m, (0, 0), s); st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); Y = np.array([.2126, .7152, .0722], np.float32)
A = dec(tifffile.imread(sys.argv[1]).astype(np.float32) / 65535).astype(np.float32); B = np.clip(warp(dec(tifffile.imread(sys.argv[2]).astype(np.float32) / 65535).astype(np.float32)), 0, 1); h, w = A.shape[:2]
B *= (1 - np.load(W + 'm/floor/cut2.npy').astype(np.float32) / 255)[..., None]; al = np.load(W + (sys.argv[4] if len(sys.argv) > 4 else 'm/floor/alpha.npy')).astype(np.float32) / 255
wide = lambda k: cv2.resize(k.astype(np.float32), (w, h)); K = wide(np.load(W + 'm/crossed/mix-map.npy'))
z = np.zeros((h // 4, w // 4), np.uint8); cv2.fillPoly(z, [np.array(TRUNK, np.int32) // 4], 1); e = np.zeros_like(z, np.float32)
for x, y, a, b in EYES: cv2.ellipse(e, (x, y), (a + 6, b + 6), 0, 0, 360, 1., -1)
limb = wide(G(1 - z.astype(np.float32), 4)); eye = wide(G(e, 4)); C = np.clip(K + .35 * limb, 0, 1) * (1 - eye); K = np.clip(K + .75 * limb, 0, 1) * (1 - eye)      # C: colour, K: broad light
def light(m): y = m @ Y; return np.where(y > .008856, 116 * np.cbrt(y) - 16, 903.3 * y).astype(np.float32), y
La, Ya = light(A); Lb, Yb = light(B)
def share(a, b, s, bias):      # how much of this layer comes from the crossed picture: by the rms of each round the place
    q = lambda d: cv2.resize(d, (w // 2, h // 2), interpolation=cv2.INTER_AREA); ra, rb = (np.sqrt(np.maximum(G(q(d * d), s / 2), 0)) for d in (a, b))
    return cv2.resize(st(np.log2((rb + .3) / (ra + .3)) + bias, -.5, .5).astype(np.float32), (w, h))
O = La * (1 - K) + Lb * K; N = []; take = np.zeros((h, w), np.float32); base = G(La, 12) * (1 - K) + G(Lb, 12) * K; L = base
for lo, hi, bias in ((3, 12, .25), (0, 3, 0.)):
    da, db = ((G(m, lo) if lo else m) - G(m, hi) for m in (La, Lb)); s = np.maximum(share(da, db, 14, bias), np.maximum(.85 * limb, K)) * (1 - eye)
    d = da * (1 - s) + db * s; band = (1 - K) * st(base, 28, 45); d = d - .35 * band * s * np.maximum(d - np.maximum(da, 0), 0)      # on the lit bands the crossed picture may cut pits, but lifts less: light above the band only pales it
    L = L + d; take = np.maximum(take, limb * s * st(db - da, 1.5, 7)); N.append(s)
    was = da * (1 - K) + db * K; print('layer %g to %g px: crossed gives %.0f %% on shield and wing cases, %.0f %% elsewhere' % (lo, hi, 100 * s[(limb < .1) & (al > .8)].mean(), 100 * s[(limb > .9) & (al > .8)].mean()))
L = np.clip(L, 0, 97) * np.minimum(al * 1.02, 1); c = np.clip(np.maximum(C, take), 0, 1)[..., None]; Yo = np.where(L > 8, ((L + 16) / 116) ** 3, L / 903.3).astype(np.float32)
u = A / np.maximum(Ya, 1e-4)[..., None] * (1 - c) + B / np.maximum(Yb, 1e-4)[..., None] * c; u /= np.maximum(u @ Y, 1e-3)[..., None]
R = into(u * Yo[..., None], Yo, .97)      # both pictures were fitted to the screen softly before: once is enough
R[al == 0] = 0; tifffile.imwrite(sys.argv[3], (enc(R) * 65535 + .5).astype(np.uint16), photometric='rgb')
for n, m in zip(('middle', 'fine'), N): cv2.imwrite(W + 'look/y/share-%s.png' % n, (cv2.resize(m * al, (w // 8, h // 8), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8))
