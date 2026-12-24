"""python mix.py harsh.tiff crossed.tiff out.tiff [map.png] : two finished pictures of one animal, mixed by place on shield and wing cases only.
Crossed light goes where the harsh picture is greyed by glare: where the colour of the crossed one is purer over some 60 px, and on the dark skin. The harsh one keeps its lit bands.
Registration: the crossed master was moved by whole pixels (+6, -1); the rest of the plain fit in shift.json (median 0.8, at most 1.9 px on the animal) is taken out here by one cubic resampling."""
import cv2, json, sys, numpy as np, tifffile
from hand import TRUNK
from see import dec, enc
from where import W
cv2.setNumThreads(4); st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
A, B = (dec(tifffile.imread(f).astype(np.float32) / 65535) for f in sys.argv[1:3]); h, w = A.shape[:2]
f = np.array(json.load(open(W + 'src/crossed/shift.json'))['fit']); f[0] -= (-6, 1)      # rows: shift, per 1000 px of x, of y, from the middle (3168, 4752)
M = np.array([[1 + f[1, 0] / 1000, f[2, 0] / 1000, f[0, 0] - 3.168 * f[1, 0] - 4.752 * f[2, 0]], [f[1, 1] / 1000, 1 + f[2, 1] / 1000, f[0, 1] - 3.168 * f[1, 1] - 4.752 * f[2, 1]]])
B = np.clip(cv2.warpAffine(B, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP), 0, 1)
q = lambda m: cv2.GaussianBlur(cv2.resize(m, (w // 4, h // 4), interpolation=cv2.INTER_AREA), (0, 0), 7)      # about 60 px across
a, b = q(A), q(B); ch = lambda m: 1 - m.min(-1) / (m.max(-1) + .004); la = a.max(-1)
d = ch(b) - ch(a); k = np.maximum.reduce([st(d, .02, .22), 1 - st(la, .02, .07), st(d, -.03, .07) * (1 - st(la, .08, .16))]); z = np.zeros(k.shape, np.uint8); cv2.fillPoly(z, [np.array(TRUNK, np.int32) // 4], 1)
k = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 6) * cv2.GaussianBlur(z.astype(np.float32), (0, 0), 4); K = cv2.resize(k, (w, h))[..., None]
O = A * (1 - K) + B * K; tifffile.imwrite(sys.argv[3], (enc(O) * 65535 + .5).astype(np.uint16), photometric='rgb')
if len(sys.argv) > 4: np.save(W + 'm/crossed/mix-map.npy', k); cv2.imwrite(sys.argv[4], (k * 255).astype(np.uint8))
print('crossed light holds %.0f %% of shield and wing cases' % (100 * k[z > 0].mean()))
