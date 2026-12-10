"""Census lane, part 2: the layered inversion on a real registered crop stack.

  python invert_real.py <stack name> split=<plane> c=<px per plane> [x= y= size=] [zoom=2] [gain=6]
                        [hold=78,79] [scales=0.6,1,1.5]

Two depth groups: the front layer is whatever is in focus at planes >= split, the back layer at planes < split.

  1. focus measure per pixel and plane (twolayer.analyse); front plane kF(x) = the strongest plane >= split,
     back plane kB(x) = the strongest plane < split.
  2. front label: the front measure is significant (above `thr` times the floor) and a local ridge of the front
     frame; matte M by the colour line between the front colour (taken on the ridge) and the defocused
     background under it (the front frame's own neighbourhood outside the label, normalised convolution).
     Premultiplied front P = M x front colour.
  3. for every back plane k: veil S_k = sum over front-depth bins of (P_bin * D(c |k - bin|)),
     pupil share A_k = 1 - sum (M_bin * D(...)); de-veiled back frame B_k = (I_k - S_k) / max(A_k, 0.3).
  4. pictures, all from the same unrestored planes and one transform:
       strongest   per pixel the plane with the largest focus measure (what a contrast-driven choice shows)
       front first per pixel the front plane where the front label holds, else the back plane
       layered     P + (1 - M) x B_kB: the front layer over the de-veiled back layer
  5. held-out check: frames in `hold` (between the two groups, used nowhere above) are predicted as
       S_k + A_k x (B * D(c |k - kB|)) and compared with the observed frame, for the calibrated c and for
       wrong radii (`scales`); also the naive prediction that ignores the front layer's change (the back
       frame blurred by the same amount). rms over the pixels within 1.5 radii of the front label.

Prints the veil removed (mean of I_kB - B_kB over back pixels within one radius of the front label, in units
of the front layer's median excess over the back), and the held-out errors.
"""
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import layers as L  # noqa: E402
import twolayer  # noqa: E402
from stackview import show, OUT  # noqa: E402

pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
name = pos[0]
split = int(kv['split'])
c = float(kv['c'])
a = twolayer.analyse(name)
z, planes, E = a['z'], a['planes'].tolist(), a['E']
x0, y0 = int(kv.get('x', 0)), int(kv.get('y', 0))
size = int(kv.get('size', E.shape[1] - max(x0, y0)))
pad = 40
xs, ys = max(0, x0 - pad), max(0, y0 - pad)
xe, ye = min(E.shape[2], x0 + size + pad), min(E.shape[1], y0 + size + pad)
sl = (slice(ys, ye), slice(xs, xe))
Mc = z['colour']
white = float(z['white'])
rgb = np.stack([(z['rgb'][i][sl] @ Mc.T) / white for i in range(len(planes))]).astype(np.float64)
E = E[:, sl[0], sl[1]]
floor = float(np.median(a['floor']))
isplit = planes.index(split)
kF = isplit + E[isplit:].argmax(axis=0)
kB = E[:isplit].argmax(axis=0)
eF = E[isplit:].max(axis=0)
eB = E[:isplit].max(axis=0)
If = np.take_along_axis(rgb, kF[None, :, :, None], axis=0)[0]
Ib = np.take_along_axis(rgb, kB[None, :, :, None], axis=0)[0]
thr = float(kv.get('thr', 12))
label = eF > thr * floor
label = ndi.binary_opening(label, iterations=1)
# defocused background under the front structure: the front frame outside the label, normalised convolution
w = (~ndi.binary_dilation(label, iterations=2)).astype(float)
wn = ndi.gaussian_filter(w, 5.0) + 1e-6
Bb = np.stack([ndi.gaussian_filter(If[..., ch] * w, 5.0) for ch in range(3)], axis=-1) / wn[..., None]
ex = np.clip((If - Bb).mean(axis=-1), 0, None)
ridge = label & (ex >= 0.85 * ndi.grey_dilation(ex, size=(5, 5))) & (ex > np.percentile(ex[label], 30) if label.any() else False)
rw = ndi.gaussian_filter(ridge.astype(float), 3.0) + 1e-9
Fc = np.stack([ndi.gaussian_filter(If[..., ch] * ridge, 3.0) for ch in range(3)], axis=-1) / rw[..., None]
num = ((If - Bb) * (Fc - Bb)).sum(axis=-1)
den = ((Fc - Bb) ** 2).sum(axis=-1) + 1e-9
M = np.clip(num / den, 0, 1) * ndi.binary_dilation(label, iterations=1)
P = M[..., None] * Fc
bins = sorted(set(kF[M > 0.05].tolist()))


def veil(k, scale=1.0, law='disc'):
    S = np.zeros_like(If)
    al = np.zeros(M.shape)
    for b in bins:
        sel = (kF == b) & (M > 0.02)
        if not sel.any():
            continue
        r = c * scale * abs(planes[k] - planes[b])
        S += L.conv(P * sel[..., None], r, law)
        al += L.conv(M * sel, r, law)
    return S, np.clip(1 - al, 0, 1)


back_planes = sorted(set(kB[M < 0.5].tolist()))
Bk = {}
Sk = {}
Ak = {}
for k in back_planes:
    S, A = veil(k)
    Sk[k], Ak[k] = S, A
    Bk[k] = (rgb[k] - S) / np.maximum(A, 0.3)[..., None]
Bstack = np.stack([Bk.get(k, rgb[k]) for k in range(isplit)])
Bh = np.take_along_axis(Bstack, kB[None, :, :, None], axis=0)[0]
strongest = np.where((eF > eB)[..., None], If, Ib)
front_first = np.where((M > 0.5)[..., None], If, Ib)
layered = P + (1 - M[..., None]) * Bh
inner = (slice(y0 - ys, y0 - ys + size), slice(x0 - xs, x0 - xs + size))
rmed = c * float(np.median((np.array(planes)[kF] - np.array(planes)[kB])[M > 0.5])) if (M > 0.5).any() else 0
near = ndi.binary_dilation(M > 0.5, iterations=max(1, int(round(rmed)))) & (M < 0.05)
contrast = float(np.median(ex[ridge])) if ridge.any() else 1.0
dv = (Ib - Bh).mean(axis=-1)
print('%s split %d c %.2f: front label %.3f of the window, matte mean %.3f, front bins %d..%d, median radius %.1f px' % (name, split, c, label[inner].mean(), M[inner].mean(), planes[bins[0]], planes[bins[-1]], rmed))
print('  front excess over the back (median on the ridge) %.4f tone whites; back level near the front (median) %.4f' % (contrast, float(np.median(Ib.mean(axis=-1)[near & True]))))
print('  veil removed from the back frames within one radius of the front: mean %.5f tone whites = %.3f of the front excess = %.3f of the back level; p90 %.3f of the front excess' % (
    dv[near].mean(), dv[near].mean() / contrast, dv[near].mean() / float(np.median(Ib.mean(axis=-1)[near])), np.percentile(dv[near], 90) / contrast))
print('  pupil share A over those pixels: median %.3f, 5th pct %.3f' % (np.median(np.take_along_axis(np.stack([Ak.get(k, np.ones(M.shape)) for k in range(isplit)]), kB[None], axis=0)[0][near]), np.percentile(np.take_along_axis(np.stack([Ak.get(k, np.ones(M.shape)) for k in range(isplit)]), kB[None], axis=0)[0][near], 5)))
# does the master keep the veil? level of the master over the same back pixels, against the veiled and the
# de-veiled back frame, normalised by the same ratio over far single-layer pixels (which calibrates the colour fit)
far = (~ndi.binary_dilation(M > 0.05, iterations=max(2, int(round(2 * rmed))))) & (eB > 12 * floor)
ml = (z['master'][sl] / white).mean(axis=-1)
il, bl = Ib.mean(axis=-1), Bh.mean(axis=-1)
if far.sum() > 200 and near.sum() > 200:
    cal = ml[far].mean() / il[far].mean()
    kept = (ml[near].mean() / cal - bl[near].mean()) / max(il[near].mean() - bl[near].mean(), 1e-12)
    print('  master level / back-frame level: far pixels %.3f (n %d), near pixels %.3f (n %d); de-veiled / back frame near %.3f' % (cal, far.sum(), ml[near].mean() / il[near].mean(), near.sum(), bl[near].mean() / il[near].mean()))
    print('  share of the back frames\' veil that the master keeps (1 = all, 0 = none): %.2f' % kept)
# held-out frames
zone = ndi.binary_dilation(M > 0.5, iterations=max(1, int(round(1.5 * rmed))))
for hp in [int(v) for v in kv.get('hold', '').split(',') if v]:
    kh = planes.index(hp)
    obs = rgb[kh]
    kb_med = int(np.median(kB[zone]))
    out = []
    for sc in [float(v) for v in kv.get('scales', '0.6,1,1.5').split(',')]:
        S, A = veil(kh, sc)
        rb = c * sc * abs(hp - planes[kb_med])
        # the back layer as estimated at its median plane, defocused to the held-out plane
        Bsrc = Bk.get(kb_med, rgb[kb_med])
        pred = S + A[..., None] * L.conv(Bsrc, rb)
        out.append((sc, float(np.sqrt(((pred - obs)[zone] ** 2).mean()))))
    naive = L.conv(rgb[kb_med], c * abs(hp - planes[kb_med]))
    en = float(np.sqrt(((naive - obs)[zone] ** 2).mean()))
    ref = float(np.sqrt(((obs - obs[zone].mean(axis=0))[zone] ** 2).mean()))
    print('  held-out plane %d (back plane %d): rms error / rms of the frame: ' % (hp, planes[kb_med]) + '  '.join('radius x%.2g %.3f' % (s, e / ref) for s, e in out) + '  | back frame only, blurred %.3f' % (en / ref))
gain, zoom = float(kv.get('gain', 6)), int(kv.get('zoom', 2))
mas = z['master'][sl] / white
panels = [mas[inner] * gain, strongest[inner] * gain, front_first[inner] * gain, layered[inner] * gain, np.repeat(M[inner][..., None], 3, axis=-1)]
f = OUT / ('%s-layered-master-strongest-frontfirst-layered-matte-x%d-y%d-s%d-x%dview-gain%g.png' % (name, x0, y0, size, zoom, gain))
Image.fromarray(show(panels, zoom)).save(f)
print(f)
g = OUT / ('%s-layered-backframe-before-after-veil-x%d-y%d-s%d-x%dview-gain%g.png' % (name, x0, y0, size, zoom, gain))
Image.fromarray(show([Ib[inner] * gain, Bh[inner] * gain, np.clip((Ib - Bh)[inner] * gain * 4, 0, 1)], zoom)).save(g)
print(g)
