"""E14 premise: does a glint come into focus at a different depth from the cuticle under it?

  python e14-glint-depth.py <highlight cache> <glints.npz> <base cache> <out.json> [--K 12]

Caches are glint-cache.py's (one member of every highlight group / every base plane, raw mosaic
cubes with consecutive-frame similarities); glints.npz is glint-track.py's on the highlight cache.

Glint depth: per track, a parabola in focus position fitted to the glint's size (glint-fit.py's
method); compact, well-fitted tracks only. Absolute focus = seed frame's focus + vertex.

Body depth around the glint, from the long (base) exposures at the same plane: the glint's seed
position carried through base frames b0-K .. b0+K. Per frame, a 129 px raw window binned 2x2 to
luma; capped at 8 x the window median (surface-depth.rs's cap, so a glint cannot be the peak);
pixels within 3 binned px of a capped pixel, and within 4 binned px of the glint's centre, are
excluded so the capped plateau's own edge is not energy. Contrast energy = mean over the annulus
(6 to 30 binned px) of the fine band (Gaussian 0.7 minus 1.6) squared, over the annulus mean
squared. Curve smoothed 1-2-1; peak by log-parabola on the three points around the maximum;
confident when the peak is at least --rise (1.5) times the mean of the curve's three end points
at each side and at least 3 frames inside the window. --s0max (3 px^2) selects compact glints.

Null (the method's own precision, no glint physics): the same body measurement split into two
halves of the annulus (left and right of the glint); their difference's spread is what two
estimates of one surface disagree by. A glint offset inside that spread is not established.

Also reported: the veiled share, the area of the glints' defocused discs at the body's focus (disc
diameter = measured growth x |offset|) summed over confident tracks, as a share of the subject.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

hl, gpath, base, out = (pathlib.Path(a) for a in sys.argv[1:5])
def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


K = opt('--K', 12)
S0_MAX = opt('--s0max', 3.0)        # in-focus glint size, px^2 (3: compact; the window truncates past ~30)
RISE = opt('--rise', 1.5)           # body curve's peak over its ends
WIN, R_IN, R_OUT, R_GLINT = 64, 6, 30, 4
hmeta = json.loads((hl / 'meta.json').read_text())
bmeta = json.loads((base / 'meta.json').read_text())
bcube = np.load(base / 'cube.npy', mmap_mode='r')
shape = bcube.shape[1:]
black = bmeta['black'][0]
d = np.load(gpath)

# -- glint depth (glint-fit.py's parabola on size) --
offs = d['offsets'].astype(np.float64)
hfocus = np.array([f['focus'] for f in hmeta['frames']], np.float64)
step = float(np.median(np.diff(hfocus)))
z = offs * step
C, ok = d['C'].astype(np.float64), d['ok']
size = 0.5 * (C[:, :, 0] + C[:, :, 1])
m = ok & np.isfinite(size) & (size < 30) & (size > 0)
w = m.astype(np.float64)
Z = np.stack([np.ones_like(z), z, z * z], 1)
A = np.einsum('no,oi,oj->nij', w, Z, Z) + 1e-9 * np.eye(3)
b = np.einsum('no,oi->ni', w * np.where(m, size, 0), Z)
good = m.sum(1) >= 6
A[~good] = np.eye(3)
sol = np.linalg.solve(A, b[..., None])[..., 0]
with np.errstate(invalid='ignore', divide='ignore'):
    z0 = -sol[:, 1] / (2 * sol[:, 2])
    s0 = sol[:, 0] - sol[:, 1] ** 2 / (4 * sol[:, 2])
res = np.where(m, size - (Z @ sol.T).T, np.nan)
rms = np.sqrt(np.nanmean(res ** 2, 1))
zlo = np.where(m, z[None], np.inf).min(1)
zhi = np.where(m, z[None], -np.inf).max(1)
compact = good & (sol[:, 2] > 1e-6) & (z0 > zlo) & (z0 < zhi) & (s0 > 0.2) & (s0 < S0_MAX) & (rms < np.maximum(1.5, 0.1 * s0))
growth = 3.17 * np.sqrt(np.clip(sol[:, 2], 0, None))           # disc diameter, px per focus unit
frame = d['frame']
zg = hfocus[frame] + z0
seed = d['seed'].astype(np.float64)
print('tracks', len(frame), 'compact', int(compact.sum()), flush=True)

# -- base frame of each glint's seed plane, and carrying positions through the base cube --
bplane = np.array([f['plane'] for f in bmeta['frames']])
bfocus = np.array([f['focus'] for f in bmeta['frames']], np.float64)
hplane = np.array([f['plane'] for f in hmeta['frames']])
b0 = np.array([int(np.argmin(np.abs(bfocus - hfocus[f]))) for f in frame])
same_plane = bplane[b0] == hplane[frame]


def carry(p, fit, inverse=False):
    cy, cx = shape[0] / 2, shape[1] / 2
    y, x = p[:, 0] - cy, p[:, 1] - cx
    s, r = fit['scale_ppm'] * 1e-6, fit['rot_urad'] * 1e-6
    dy = fit['ty'] + s * y + r * x
    dx = fit['tx'] + s * x - r * y
    sg = -1 if inverse else 1
    return np.stack([p[:, 0] + sg * dy, p[:, 1] + sg * dx], 1)


idx = np.nonzero(compact & same_plane)[0]
n, F, O = len(idx), len(bmeta['frames']), 2 * K + 1
pos = np.full((n, O, 2), np.nan)
for direction in (1, -1):
    p = seed[idx].copy()
    j = b0[idx].copy()
    for step_k in range(K + 1):
        o = K + direction * step_k
        live = (j >= 0) & (j < F)
        pos[live, o] = p[live]
        nxt = j + direction
        for jj in np.unique(j[live & (nxt >= 0) & (nxt < F)]):
            sel = (j == jj) & live
            p[sel] = carry(p[sel], bmeta['pairs'][min(jj, jj + direction)], inverse=(direction == -1))
        j = nxt

YY, XX = np.mgrid[-WIN // 2:WIN // 2, -WIN // 2:WIN // 2].astype(np.float32) + 0.5
RR = np.hypot(YY, XX)
ANN = (RR >= R_IN) & (RR <= R_OUT)
LEFT, RIGHT = ANN & (XX < 0), ANN & (XX >= 0)
energy = np.full((n, O, 3), np.nan)     # whole annulus, left half, right half
for j in range(F):
    rows = [(t, o) for t in range(n) for o in [j - b0[idx[t]] + K] if 0 <= o < O]
    if not rows:
        continue
    frame_j = np.asarray(bcube[j]).astype(np.float32) - black
    for t, o in rows:
        cy, cx = pos[t, o]
        if not np.isfinite(cy):
            continue
        y0, x0 = int(round(cy)) - WIN, int(round(cx)) - WIN
        y0 -= y0 % 2
        x0 -= x0 % 2
        if y0 < 0 or x0 < 0 or y0 + 2 * WIN > shape[0] or x0 + 2 * WIN > shape[1]:
            continue
        raw = frame_j[y0:y0 + 2 * WIN, x0:x0 + 2 * WIN]
        lum = raw.reshape(WIN, 2, WIN, 2).sum((1, 3))
        cap = 8 * max(float(np.median(lum)), 1.0)
        capped = lum >= cap
        lum = np.minimum(lum, cap)
        band = ndimage.gaussian_filter(lum, 0.7) - ndimage.gaussian_filter(lum, 1.6)
        keep = ~ndimage.binary_dilation(capped, iterations=3) & (RR > R_GLINT)
        for k, region in enumerate((ANN, LEFT, RIGHT)):
            r = region & keep
            if r.sum() < 40:
                continue
            mean = float(lum[r].mean())
            if mean > 0:
                energy[t, o, k] = float((band[r] ** 2).mean()) / mean ** 2
    if j % 20 == 0:
        print('base frame', j, 'of', F, flush=True)


def peak(curve):
    """curve (n,O) -> vertex in frames from the centre, confident."""
    c = np.where(np.isfinite(curve), curve, 0)
    sm = c.copy()
    sm[:, 1:-1] = 0.25 * c[:, :-2] + 0.5 * c[:, 1:-1] + 0.25 * c[:, 2:]
    i = np.argmax(sm, 1)
    inner = (i > 0) & (i < O - 1) & np.isfinite(curve).all(1)
    a = np.log(np.maximum(sm[np.arange(len(i)), np.clip(i - 1, 0, O - 1)], 1e-12))
    b_ = np.log(np.maximum(sm[np.arange(len(i)), i], 1e-12))
    c_ = np.log(np.maximum(sm[np.arange(len(i)), np.clip(i + 1, 0, O - 1)], 1e-12))
    den = a - 2 * b_ + c_
    with np.errstate(invalid='ignore', divide='ignore'):
        v = i + np.where(den < 0, 0.5 * (a - c_) / den, 0) - K
    # Confidence: the peak's rise over the curve's ends (three points each), which lie at least
    # 9 frames (54 units) from any interior peak: past the texture's half-width (34 units).
    ends = 0.5 * (sm[:, :3].mean(1) + sm[:, -3:].mean(1))
    conf = sm.max(1) / np.maximum(ends, 1e-12)
    return v, inner & (conf >= RISE) & (np.abs(v) < K - 3)


bstep = float(np.median(np.diff(bfocus)))
vb, okb = peak(energy[:, :, 0])
vl, okl = peak(energy[:, :, 1])
vr, okr = peak(energy[:, :, 2])
zb = bfocus[b0[idx]] + vb * bstep
off_units = zg[idx] - zb                              # glint focus minus body focus, lens units
null_units = (vl - vr) * bstep / np.sqrt(2)           # one estimate's disagreement with the truth


def q(v):
    v = v[np.isfinite(v)]
    if not len(v):
        return {'n': 0}
    return {'n': int(len(v)), **{f'p{p}': round(float(np.percentile(v, p)), 2) for p in (5, 25, 50, 75, 95)},
            'mad_sigma': round(1.4826 * float(np.median(np.abs(v - np.median(v)))), 2)}


both = okb
nul = okl & okr
res = {
    'base_step_units': bstep, 'highlight_step_units': step, 'K_frames': K,
    'tracks': int(len(frame)), 'compact': int(compact.sum()), 'measured': n,
    'confident_body': int(both.sum()),
    'glint_minus_body_units': q(off_units[both]),
    'glint_minus_body_planes': q(off_units[both] / bstep),
    'abs_offset_planes': q(np.abs(off_units[both]) / bstep),
    'null_one_estimate_units': q(null_units[nul]),
    'share_beyond_2_planes': round(float(np.mean(np.abs(off_units[both]) > 2 * bstep)), 3) if both.any() else None,
    'share_beyond_4_planes': round(float(np.mean(np.abs(off_units[both]) > 4 * bstep)), 3) if both.any() else None,
    'growth_px_per_unit': q(growth[idx][both]),
    'disc_at_body_focus_px': q(growth[idx][both] * np.abs(off_units[both])),
}
# by field position, so a sign that flips across the dome shows
cy, cx = shape[0] / 2, shape[1] / 2
ry = seed[idx, 0] - cy
res['by_half'] = {name: q(off_units[both & sel] / bstep) for name, sel in
                  (('top', ry < 0), ('bottom', ry >= 0))}
pathlib.Path(out).write_text(json.dumps(res, indent=1))
np.savez_compressed(pathlib.Path(out).with_suffix('.npz'), idx=idx, seed=seed[idx], zg=zg[idx], zb=zb, okb=okb,
                    vl=vl, vr=vr, okl=okl, okr=okr, growth=growth[idx], energy=energy.astype(np.float32))
print(json.dumps(res, indent=1))
