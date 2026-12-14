"""Lane expose-long: lane pair's masters.py (pair/scripts/masters.py), with the scratch path changed, three more
rings (the protocol's bands B1 0.06-0.15, B2 0.15-0.30 and B3 read below the cutoff, 0.30-0.41) and the plants
taking the reference tags as arguments. The tile classes are lane pair's tiles.json, copied unchanged.

Lane pair: measures on the rendered linear masters.

  python masters.py select   <ref tag> <tag> ...      tiles, chosen once on the mean of the listed default renders
  python masters.py extract  <tag> ...                each render's tiles mapped onto the reference's grid, in its units
  python masters.py measure  <out.json>               every measure below

Geometry. Every render is mapped onto the reference render (B5, default) by an affine field fitted to per-tile phase
correlation shifts on textured tiles (robust: two passes, residuals over 0.75 px dropped); each tile is cut at the
field's integer shift and moved by the remaining sub-pixel part in the Fourier domain. Units: each render is divided per
channel by its exposure scale against the reference (median over subject tiles of tile-mean ratios), so every power
below is in the reference's (1 s) units: matched tone.

Tiles: 256 px, non-overlapping, on the reference grid, one tile in from the frame. Chosen once in `select`, on the mean
of the listed default renders (no arm favoured), before any ratio is computed: subject = tile level over GROUND_FRAC of
the 99th percentile tile level; dark = darkest third of subject tiles; smooth = lowest third of the mean's high-band
(0.15-0.35 cycles/px) power over level squared; lit texture = level over the subject median and texture in the top third.

Per tile, channel and ring (cycles/px of the master): F = FFT(Hann x (tile - mean)), after the second tile of a pair is
level-matched to the first per channel.
  noise  N(X1, X2) = 1/2 sum |F1 - F2|^2            (half the power of a repeat difference)
  cross  C(X1, X2) = sum Re F1 conj(F2)             (what both carry: noise averages out)
  own    O(X)      = sum |F|^2
Arm measures (the c1 review's plan): an arm is two captures of one plan. Noise ratio N_B / N_A; detail amplitude
sqrt(C_B / C_A); detail over noise (C_B / N_B) / (C_A / N_A). Median over the class's tiles, 95 % bootstrap over tiles.
How they can be fooled: N also holds anything that differs between the two captures (focus repeatability, drift,
election differences between folds), so on texture it overstates noise; C counts anything deterministic in the scene
or the pipeline (demosaic leaks, restoration halos) as detail. The nulls below measure the first; the blur and noise
plants show the operators respond as designed.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

SCR = pathlib.Path('C:/strehl-scratch/impl/expose-long')
OUT = SCR / 'out'
TIL = SCR / 'tiles'
T = 256
GROUND_FRAC = 0.08
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50), (0.06, 0.15), (0.15, 0.30), (0.30, 0.41)]
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
FY, FX = f1[:, None] * np.ones((1, T)), f1[None, :] * np.ones((T, 1))
HANN = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in RINGS]


def load(tag):
    m = tifffile.imread(str(OUT / tag / 'master.tiff'))
    return m[..., :3].astype(np.float32)


def luma(img):
    return img.mean(2)


def grid(h, w):
    return [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]


def fit_affine(ref_l, l, pts):
    """Shift of l against ref_l (l(p + s) = ref_l(p)) per tile; affine s(p) by robust least squares."""
    # coarse global shift on 8x-binned luma
    def binned(a):
        h, w = (a.shape[0] // 8) * 8, (a.shape[1] // 8) * 8
        return a[:h, :w].reshape(h // 8, 8, w // 8, 8).mean((1, 3))
    g, _, _ = phase_cross_correlation(binned(ref_l), binned(l), upsample_factor=4, normalization=None)
    g0 = -np.round(g * 8).astype(int)
    rows = []
    for y, x in pts:
        a = ref_l[y:y + T, x:x + T]
        yy, xx = y + g0[0], x + g0[1]
        if yy < 0 or xx < 0 or yy + T > l.shape[0] or xx + T > l.shape[1]:
            continue
        b = l[yy:yy + T, xx:xx + T]
        s, _, _ = phase_cross_correlation((a - a.mean()) * HANN, (b - b.mean()) * HANN, upsample_factor=50,
                                          normalization=None)
        rows.append((y + T / 2, x + T / 2, g0[0] - s[0], g0[1] - s[1]))
    R = np.array(rows)
    X = np.c_[np.ones(len(R)), R[:, 0], R[:, 1]]
    keep = np.hypot(R[:, 2] - np.median(R[:, 2]), R[:, 3] - np.median(R[:, 3])) < 6.0
    for lim in (4.0, 2.0, 1.0, 0.75, 0.75):
        cy, *_ = np.linalg.lstsq(X[keep], R[keep, 2], rcond=None)
        cx, *_ = np.linalg.lstsq(X[keep], R[keep, 3], rcond=None)
        res = np.hypot(X @ cy - R[:, 2], X @ cx - R[:, 3])
        keep = res < lim
    return dict(cy=cy.tolist(), cx=cx.tolist(), n=int(keep.sum()), of=len(R),
                rms=float(np.sqrt(np.mean(res[keep] ** 2))), global_bin8=g0.tolist())


def shift_at(aff, y, x):
    p = np.array([1.0, y + T / 2, x + T / 2])
    return float(p @ aff['cy']), float(p @ aff['cx'])


def cut(img, aff, y, x):
    sy, sx = shift_at(aff, y, x)
    iy, ix = int(np.round(sy)), int(np.round(sx))
    fy, fx = sy - iy, sx - ix
    t = img[y + iy:y + iy + T, x + ix:x + ix + T].astype(np.float64)
    if t.shape[:2] != (T, T):
        return None
    ph = np.exp(2j * np.pi * (FY * fy + FX * fx))
    return np.stack([np.fft.ifft2(np.fft.fft2(t[..., c]) * ph).real for c in range(3)], -1).astype(np.float32)


def textured_points(ref_l, n=150):
    h, w = ref_l.shape
    c = []
    lv = np.array([ref_l[y:y + T, x:x + T].mean() for y, x in grid(h, w)])
    floor = 0.3 * np.percentile(lv, 90)
    for y, x in grid(h, w):
        t = ref_l[y:y + T, x:x + T]
        lvl = t.mean()
        if lvl < floor:
            continue
        hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
        c.append(((hp ** 2).mean() / max(lvl, 1e-6) ** 2 if lvl > 0 else 0, y, x))
    c.sort()
    return [(y, x) for _, y, x in c[-n:]]


def geometry(tag, ref):
    p = TIL / ('%s.geom.json' % tag)
    if p.exists():
        return json.loads(p.read_text())
    ref_img = load(ref)
    ref_l = luma(ref_img)
    img = load(tag)
    aff = fit_affine(ref_l, luma(img), textured_points(ref_l))
    # exposure scale per channel on lit tiles of the reference
    h, w = ref_l.shape
    rat, lv = [], []
    for y, x in grid(h, w):
        a = ref_img[y:y + T, x:x + T].reshape(-1, 3).mean(0)
        b = cut(img, aff, y, x)
        if b is None:
            continue
        rat.append(b.reshape(-1, 3).mean(0) / np.maximum(a, 1e-9))
        lv.append(a.mean())
    rat, lv = np.array(rat), np.array(lv)
    lit = lv > np.percentile(lv, 60)
    aff['scale'] = np.median(rat[lit], 0).tolist()
    aff['ref'] = ref
    TIL.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(aff, indent=1))
    return aff


def select(ref, tags):
    """tags: the default renders; the first two are arm A's repeats, the next two arm B's, any more only add to the
    level. Texture is the cross power of arm A's mean with arm B's mean (0.15-0.35 cycles/px, over level squared):
    noise-free in expectation and favouring neither arm."""
    ref_img = load(ref)
    h, w = ref_img.shape[:2]
    pts = grid(h, w)
    acc = {}
    for i, t in enumerate(tags):
        g = geometry(t, ref)
        img = load(t)
        k = np.array(g['scale'], np.float32)
        slot = 0 if i < 2 else (1 if i < 4 else 2)
        for y, x in pts:
            c = cut(img, g, y, x)
            if c is None:
                continue
            e = acc.setdefault((y, x), [np.zeros((T, T, 3), np.float32) for _ in range(3)] + [0, [0, 0, 0]])
            e[slot] += c / k
            e[3] += 1
            e[4][slot] += 1
        print('geometry', t, {k2: g[k2] for k2 in ('n', 'of', 'rms', 'scale')}, flush=True)
    rows = []
    ring = (FR >= 0.15) & (FR < 0.35)
    for (y, x), e in acc.items():
        if e[3] != len(tags):
            continue
        a = (e[0] / e[4][0]).mean(2)
        b = (e[1] / e[4][1]).mean(2)
        lvl = float((e[0] + e[1] + e[2]).mean() / 1.0 / 3.0 * 3.0 / len(tags) * 1.0)
        lvl = float(sum(v.mean() for v in e[:3]) / len(tags))
        Fa = np.fft.fft2((a - a.mean()) * HANN)
        Fb = np.fft.fft2((b - b.mean()) * HANN)
        hb = float((Fa[ring] * np.conj(Fb[ring])).real.sum() / max(lvl, 1e-9) ** 2)
        rows.append(dict(y=y, x=x, level=lvl, texture=hb))
    lv = np.array([r['level'] for r in rows])
    top = np.percentile(lv, 99)
    subj = [r for r in rows if r['level'] > GROUND_FRAC * top]
    sl = np.array([r['level'] for r in subj])
    st = np.array([r['texture'] for r in subj])
    l33 = np.percentile(sl, 33.3)
    t33, t67 = np.percentile(st, [33.3, 90.0])
    for r in subj:
        r['dark'] = bool(r['level'] <= l33)
        r['smooth'] = bool(r['texture'] <= t33)
        # 'lit_texture' (name kept): the top tenth of shared detail, at any level above the ground (on this subject the
        # textured head is darker than the bright defocused pronotum, so a level floor would remove it)
        r['lit_texture'] = bool(r['texture'] >= t67)
    # in focus inside the slab, from the fold-free reductions: the fine arm's through-focus peak z* (B5 and B6, bands
    # B1 and B2) at least 10 units inside the span, and the peak's B1 signal over 8x one plane's noise in both arms
    import photons
    X = {t: photons.load(t) for t in ('B5', 'B6', 'B7', 'B2')}
    for r in subj:
        ty, tx = r['y'] // T, r['x'] // T
        zs, ok = [], True
        for t in ('B5', 'B6', 'B7', 'B2'):
            x = X[t]
            snr = np.nanmax(x['S'][:, ty, tx, 0]) / np.nanmedian(x['N'][:, ty, tx, 0])
            ok &= bool(snr > 8) and bool(x['C'][:, ty, tx].max() == 0)
        for t in ('B5', 'B6'):
            for kb in (0, 1):
                z, _, _ = photons.gpeak(X[t]['pos'], X[t]['S'][:, ty, tx, kb])
                if np.isfinite(z):
                    zs.append(z)
        z = float(np.mean(zs)) if zs else float('nan')
        r['z'] = z
        r['snr8_all'] = bool(ok)
        # in focus inside the slab: textured, and the fine arm's peak found between planes, inside the span
        r['in_span'] = bool(r['lit_texture'] and np.isfinite(z) and 56230 <= z <= 56490)
    meta = dict(ref=ref, chosen_on=tags, ground_frac=GROUND_FRAC, top_level=float(top), tiles_total=len(rows),
                subject=len(subj), dark=int(sum(r['dark'] for r in subj)), smooth=int(sum(r['smooth'] for r in subj)),
                lit_texture=int(sum(r['lit_texture'] for r in subj)), in_span=int(sum(r['in_span'] for r in subj)),
                in_span_lit=int(sum(r['in_span'] and r['lit_texture'] for r in subj)),
                thresholds=dict(level33=l33, texture33=t33, texture67=t67))
    (TIL / 'tiles.json').write_text(json.dumps(dict(meta=meta, tiles=subj), indent=0))
    print(json.dumps(meta, indent=1))


def extract(tags):
    sel = json.loads((TIL / 'tiles.json').read_text())
    ref = sel['meta']['ref']
    for t in tags:
        p = TIL / ('%s.npy' % t)
        if p.exists():
            continue
        g = geometry(t, ref)
        img = load(t)
        k = np.array(g['scale'], np.float32)
        out = np.stack([cut(img, g, r['y'], r['x']) / k for r in sel['tiles']])
        np.save(p, out)
        print('extract', t, out.shape, 'scale', g['scale'], 'affine rms', g['rms'], g['n'], 'of', g['of'], flush=True)


# ---------------------------------------------------------------------------------------------------------- measures
_F = {}
_SH = {}


def spectra(tag):
    if tag not in _F:
        a = np.load(TIL / ('%s.npy' % tag), mmap_mode='r')
        n = a.shape[0]
        F = np.empty((n, 3, T, T), np.complex64)
        lv = np.empty((n, 3), np.float32)
        for i in range(n):
            for c in range(3):
                t = np.asarray(a[i, :, :, c], np.float64)
                lv[i, c] = t.mean()
                F[i, c] = np.fft.fft2((t - t.mean()) * HANN)
        _F[tag] = (F, lv)
    return _F[tag]


def ringsum(P):
    """P: (n, 3, T, T) real -> (n, 3, rings)"""
    return np.stack([P[..., m].sum(-1) for m in MASKS], -1)


def pair_terms(t1, t2, F1=None, F2=None):
    """-> N, C, O1, O2 (n, 3, rings); t2 level-matched to t1 per tile and channel."""
    Fa, la = spectra(t1) if F1 is None else F1
    Fb, lb = spectra(t2) if F2 is None else F2
    g = (la / np.maximum(lb, 1e-12))[..., None, None]
    Fb = Fb * g
    # residual registration of the second tile to the first (after both were placed by their affine fields): phase
    # correlation of the windowed luma spectra, 1/20 px; a shift over 1 px is read as a failed estimate and not applied
    key = (t1, t2)
    if key not in _SH:
        La, Lb = Fa.mean(1), Fb.mean(1)
        sh = np.zeros((Fa.shape[0], 2))
        for i in range(Fa.shape[0]):
            v, _, _ = phase_cross_correlation(La[i], Lb[i], space='fourier', upsample_factor=20, normalization=None)
            sh[i] = v if np.hypot(*v) <= 1.0 else 0.0
        _SH[key] = sh
    sh = _SH[key]
    Fb = Fb * np.exp(-2j * np.pi * (FY[None] * sh[:, 0, None, None] + FX[None] * sh[:, 1, None, None]))[:, None].astype(np.complex64)
    N = 0.5 * ringsum(np.abs(Fa - Fb) ** 2)
    C = ringsum((Fa * np.conj(Fb)).real)
    O1 = ringsum(np.abs(Fa) ** 2)
    O2 = ringsum(np.abs(Fb) ** 2)
    return N, C, O1, O2


def chsum(x):
    return x.sum(1)  # sum over R, G, B powers -> (n, rings)


def stat(v, boot=1000, seed=2):
    v = v[np.isfinite(v)]
    if len(v) < 3:
        return [float('nan')] * 3
    rng = np.random.default_rng(seed)
    j = rng.integers(0, len(v), (boot, len(v)))
    b = np.median(v[j], 1)
    return [float(np.median(v)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def fmt(s):
    return '%.3f [%.3f, %.3f]' % tuple(s)


def arm_compare(name, A, B, cls, res, quiet=False):
    """A, B: (tag1, tag2) repeats of one plan each. Ratios B over A per class, ring, channel sum and green."""
    NA, CA, _, _ = pair_terms(*A)
    NB, CB, _, _ = pair_terms(*B)
    out = {}
    for cname, m in cls.items():
        d = {}
        for lab, sel in (('rgb', lambda x: chsum(x)), ('G', lambda x: x[:, 1])):
            na, nb, ca, cb = sel(NA)[m], sel(NB)[m], sel(CA)[m], sel(CB)[m]
            d[lab] = dict(noise=[stat(nb[:, r] / na[:, r]) for r in range(len(RINGS))],
                          detail_amp=[stat(np.sqrt(np.clip(cb[:, r], 0, None) / np.clip(ca[:, r], 1e-30, None)))
                                      for r in range(len(RINGS))],
                          detail_over_noise=[stat((cb[:, r] / nb[:, r]) / (ca[:, r] / na[:, r])) for r in range(len(RINGS))],
                          cross_over_noise_A=[float(np.median(ca[:, r] / na[:, r])) for r in range(len(RINGS))],
                          cross_over_noise_B=[float(np.median(cb[:, r] / nb[:, r])) for r in range(len(RINGS))])
        out[cname] = d
        if not quiet:
            print('  %-12s n=%3d  noise %s' % (cname, m.sum(), '  '.join(fmt(s) for s in d['rgb']['noise'])))
            print('  %-12s        amp   %s' % ('', '  '.join(fmt(s) for s in d['rgb']['detail_amp'])))
            print('  %-12s        D/N   %s' % ('', '  '.join(fmt(s) for s in d['rgb']['detail_over_noise'])))
            print('  %-12s        C/N in A %s; in B %s' % ('', ' '.join('%.2g' % v for v in d['rgb']['cross_over_noise_A']),
                                                         ' '.join('%.2g' % v for v in d['rgb']['cross_over_noise_B'])))
    res[name] = dict(A=list(A), B=list(B), classes=out)
    return out


def plants(res, cls, r5='B5', r6='B6'):
    """Controls on the operators, on the reference arm (B5, B6)."""
    F5, l5 = spectra(r5)
    F6, l6 = spectra(r6)
    N0, C0, _, _ = pair_terms(r5, r6)
    # 1. added white noise to the second capture: N rises by half the added power, C unchanged
    rng = np.random.default_rng(7)
    a6 = np.load(TIL / ('%s.npy' % r6), mmap_mode='r')
    sig = float(np.median(np.sqrt(chsum(N0)[cls['smooth'], 2] / (3 * (HANN ** 2).sum() * MASKS[2].sum()))))
    Fn = np.empty_like(F6)
    Pn = np.zeros((F6.shape[0], 3, len(RINGS)))
    for i in range(F6.shape[0]):
        for c in range(3):
            t = np.asarray(a6[i, :, :, c], np.float64)
            n = rng.normal(0, sig, t.shape)
            Fn[i, c] = np.fft.fft2((t + n - (t + n).mean()) * HANN)
            Pn[i, c] = [(np.abs(np.fft.fft2((n - n.mean()) * HANN)[m]) ** 2).sum() for m in MASKS]
    N1, C1, _, _ = pair_terms(r5, r6 + '+noise', F1=(F5, l5), F2=(Fn, l6))
    exp_N = (chsum(N0) + 0.5 * chsum(Pn)) / chsum(N0)
    r = {}
    for cname in ('smooth', 'lit_texture'):
        m = cls[cname]
        r['noise_plant_' + cname] = dict(
            noise_read=[stat(chsum(N1)[m, k] / chsum(N0)[m, k]) for k in range(len(RINGS))],
            noise_expected=[float(np.median(exp_N[m, k])) for k in range(len(RINGS))],
            cross_read=[stat(chsum(C1)[m, k] / chsum(C0)[m, k]) for k in range(len(RINGS))])
    # 2. [1 2 1] blur on both captures: C reads the squared transfer
    k1 = np.array([0.25, 0.5, 0.25])
    H = (0.5 + 0.5 * np.cos(2 * np.pi * FY)) * (0.5 + 0.5 * np.cos(2 * np.pi * FX))
    Fb5, Fb6 = F5 * H, F6 * H
    N2, C2, _, _ = pair_terms(r5 + '+blur', r6 + '+blur', F1=(Fb5, l5), F2=(Fb6, l6))
    m = cls['lit_texture']
    r['blur_plant_lit_texture'] = dict(
        cross_read=[stat(chsum(C2)[m, k] / chsum(C0)[m, k]) for k in range(len(RINGS))],
        expected_H2=[float(np.mean(H[M] ** 2)) for M in MASKS])
    res['plants'] = r
    print('plant: white noise added to B6 (sigma %.3g)' % sig)
    for cname in ('smooth', 'lit_texture'):
        x = r['noise_plant_' + cname]
        print('  %-11s noise read %s | expected %s | cross read %s' % (
            cname, ' '.join('%.3f' % s[0] for s in x['noise_read']), ' '.join('%.3f' % v for v in x['noise_expected']),
            ' '.join('%.3f' % s[0] for s in x['cross_read'])))
    x = r['blur_plant_lit_texture']
    print('plant: [1 2 1] blur on both, lit texture: cross read %s | |H|^2 mean %s' % (
        ' '.join('%.3f' % s[0] for s in x['cross_read']), ' '.join('%.3f' % v for v in x['expected_H2'])))


def capture_level(res, cls, tags, ref=('B5', 'B6')):
    """Each capture X against the reference pair: band transfer g_X = mean(C(X, r1), C(X, r2)) / C(r1, r2) on lit
    texture; own noise n_X = O_X - g_X * mean(C(X, r)) on dark and smooth tiles, over the reference's own noise."""
    N0, C0, O5, O6 = pair_terms(*ref)
    n_ref = chsum(N0)  # half the difference power = mean of the two captures' noise
    out = {}
    for X in tags:
        if X in ref:
            other = ref[1] if X == ref[0] else ref[0]
            _, C, OX, _ = pair_terms(X, other)
            g = np.ones_like(chsum(C))
            nX = chsum(OX) - chsum(C)
        else:
            _, Ca, OX, _ = pair_terms(X, ref[0])
            _, Cb, _, _ = pair_terms(X, ref[1])
            Cm = 0.5 * (chsum(Ca) + chsum(Cb))
            g = Cm / chsum(C0)
            nX = chsum(OX) - Cm * g
        d = {}
        m = cls['lit_texture']
        d['transfer_lit_texture'] = [stat(np.sqrt(np.clip(g[m, k], 0, None))) for k in range(len(RINGS))]
        for cname in ('dark', 'smooth'):
            m = cls[cname]
            d['noise_' + cname] = [stat(nX[m, k] / n_ref[m, k]) for k in range(len(RINGS))]
        out[X] = d
        print('  %-6s amplitude transfer (lit texture) %s' % (X, '  '.join(fmt(s) for s in d['transfer_lit_texture'])))
        print('  %-6s own noise / ref noise, dark      %s' % ('', '  '.join(fmt(s) for s in d['noise_dark'])))
        print('  %-6s own noise / ref noise, smooth    %s' % ('', '  '.join(fmt(s) for s in d['noise_smooth'])))
    res['capture_level_vs_%s_%s' % ref] = out


def measure(out):
    sel = json.loads((TIL / 'tiles.json').read_text())
    tiles = sel['tiles']
    cls = {k: np.array([t[k] for t in tiles]) for k in ('dark', 'smooth', 'lit_texture', 'in_span')}
    cls['in_span_lit'] = cls['in_span'] & cls['lit_texture']
    cls['subject'] = np.ones(len(tiles), bool)
    have = {p.stem for p in TIL.glob('*.npy')}
    res = dict(meta=sel['meta'], rings=RINGS)
    print('rings', RINGS, '; classes', {k: int(v.sum()) for k, v in cls.items()})
    if not __import__('os').environ.get('PAIR_ONLY'):
        plants(res, cls)

    only = __import__('os').environ.get('PAIR_ONLY', '')

    def run(name, A, B):
        if only and only not in name:
            return
        if set(A) | set(B) <= have:
            print('%s: B=%s over A=%s' % (name, B, A))
            arm_compare(name, A, B, cls, res)

    # nulls first
    run('null_B6_vs_B5_with_B1', ('B5', 'B1'), ('B6', 'B1'))
    run('null_session_gap', ('B5', 'B6'), ('B1', 'B6'))
    run('null_session_gap_2', ('B5', 'B6'), ('B1', 'B5'))
    run('null_restoration_off', ('B5-nr', 'B1-nr'), ('B6-nr', 'B1-nr'))
    run('null_member1', ('B5-m1', 'B1-m1'), ('B6-m1', 'B1-m1'))
    run('null_exact', ('B5-ex', 'B1-ex'), ('B6-ex', 'B1-ex'))
    # the pair
    for suf, lab in (('', 'default'), ('-nr', 'restoration_off'), ('-m1', 'member1'), ('-ex', 'exact')):
        run('pair_%s_cross_session_A_B1B6' % lab, ('B1' + suf, 'B6' + suf), ('B2' + suf, 'B7' + suf))
        run('pair_%s_cross_session_A_B1B5' % lab, ('B1' + suf, 'B5' + suf), ('B2' + suf, 'B7' + suf))
        run('pair_%s_back_to_back_A_B5B6' % lab, ('B5' + suf, 'B6' + suf), ('B2' + suf, 'B7' + suf))
    run('longer_arm_B3B4_over_B1B6', ('B1', 'B6'), ('B3', 'B4'))
    run('longer_arm_B3B4_over_B2B7', ('B2', 'B7'), ('B3', 'B4'))
    if not only:
        print('capture level, default renders, against (B5, B6):')
        capture_level(res, cls, [t for t in ('B5', 'B6', 'B1', 'B7', 'B2', 'B3', 'B4') if t in have])
    for suf in (('-nr', '-m1', '-ex') if not only else ('-ex',)):
        tg = [t + suf for t in ('B5', 'B6', 'B1', 'B7', 'B2')]
        if set(tg) <= have:
            print('capture level, %s renders:' % suf)
            capture_level(res, cls, tg, ref=('B5' + suf, 'B6' + suf))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'select':
        select(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == 'extract':
        extract(sys.argv[2:])
    elif sys.argv[1] == 'measure':
        measure(sys.argv[2])
    else:
        raise SystemExit(__doc__)
