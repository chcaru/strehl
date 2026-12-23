"""Question 2: the exposures after the owner's +3 stop develop.   python expose.py OUT.json T1.tif T2.tif T3.tif BODY.npy

T1 and T3 are one setting (2.5 s) taken twice, T2 is 10 s. 16-bit display values, in steps of 255. For 64 px tiles of the body: the shift between the pictures is taken out (phase correlation to 1/8 px), then
difference(T1, T3) / sqrt 2 = what one 2.5 s picture holds that its twin does not (noise and movement); difference(T2, T3) = one part 2.5 s, one part 10 s, so
10 s part = sqrt(var(T2-T3) - var(T1-T3)/2). The high band only (picture less a Gaussian of 2 px). Classes by brightness of the developed tile. If the difference is noise it falls with exposure by 1/2 in amplitude
(shot noise, 4 x the light); if it is movement or the ladder it does not. The ratio to the tile's own texture says whether it can be seen."""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

s = 64
v = []
for p in sys.argv[2:5]:
    a = tifffile.imread(p)[..., 1].astype(np.float32) / 257
    v.append(a)
H, W = v[0].shape[0] // s, v[0].shape[1] // s
b = np.kron(np.load(sys.argv[5]), np.ones((8, 8), bool))
b = np.pad(b, ((0, max(0, H * s - b.shape[0])), (0, max(0, W * s - b.shape[1]))))[:H * s, :W * s].reshape(H, s, W, s).mean((1, 3)).ravel()
t = [x[:H * s, :W * s].reshape(H, s, W, s).swapaxes(1, 2).reshape(-1, s, s) for x in v]
del v
f = np.fft.fftfreq(s)
win = np.outer(np.hanning(s), np.hanning(s)).astype(np.float32)
hp = 1 - np.exp(-2 * (np.pi * 2) ** 2 * (f[:, None] ** 2 + f[None] ** 2))
sp = lambda x: (np.fft.fft2((x - x.mean((1, 2), keepdims=True)) * win) * hp).astype(np.complex64)      # noqa: E731
ph = np.exp(2j * np.pi * np.outer(np.arange(-16, 17) / 8, f))
n = (win ** 2).sum() * s * s


def diff(a, c):
    o = np.empty(len(a), np.float32)
    for i in range(0, len(a), 512):
        A, C = sp(a[i:i + 512]), sp(c[i:i + 512])
        x = A * np.conj(C)
        r = np.einsum('ty,nyx,ux->ntu', ph, x, ph, optimize=True).real.reshape(len(x), -1).argmax(1)
        p, q = np.divmod(r, 33)
        d = A * ph[p][:, :, None] * ph[q][:, None, :] - C
        o[i:i + 512] = (np.abs(d) ** 2).sum((1, 2)) / n
    return o


d13, d23 = diff(t[0], t[2]), diff(t[1], t[2])
tex = np.concatenate([(np.abs(sp(t[2][i:i + 512])) ** 2).sum((1, 2)) for i in range(0, len(t[2]), 512)]) / n
lev = t[2].mean((1, 2))
res = {}
for nme, k in {'ground': b == 0, **{'body, developed level %d to %d' % (a, z): (b == 1) & (lev >= a) & (lev < z) for a, z in ((0, 20), (20, 40), (40, 70), (70, 110), (110, 256))}}.items():
    if k.sum() < 20:
        continue
    lo = np.sqrt(d13[k] / 2)
    hi = np.sqrt(np.maximum(d23[k] - d13[k] / 2, 0))
    res[nme] = {'tiles': int(k.sum()), 'texture, rms steps': round(float(np.median(np.sqrt(tex[k]))), 2), '2.5 s own part': round(float(np.median(lo)), 2), '10 s own part': round(float(np.median(hi)), 2), 'level 2.5 s, 10 s': [round(float(np.median(t[j].mean((1, 2))[k])), 1) for j in (2, 1)]}
    print(nme, res[nme])
json.dump(res, open(sys.argv[1], 'w'), indent=1)
