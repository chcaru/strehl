"""Lane hold-picture: measures on the rendered linear masters, in the audit's units.

  python hp.py select            tiles and classes, chosen once on the mean of all six renders (no arm favoured)
  python hp.py extract           every render's tiles cut on the reference grid (H), in H's units
  python hp.py measure <out.json>

Renders (out/<tag>/master.tiff): F (furnace stack, all 20 planes), H (held stack, all 20), and the odd and even halves
of each (Fo, Fe, Ho, He: planes 1, 3, ..., 19 and 2, 4, ..., 20). The four halves share no RAW, so their noise is
independent; F shares RAWs with Fo and Fe only, H with Ho and He only.

Geometry and units as the pair lane's masters.py: an affine field fitted to per-tile phase-correlation shifts maps each
render onto H; each tile is cut at the integer shift and moved by the sub-pixel rest in the Fourier domain; then a
per-tile residual registration (at most 1 px) for each pair of tiles. Each render is divided per channel by its
exposure scale against H (median of tile-mean ratios on lit tiles), so all powers are at matched tone in H's units.

Bands (cycles per master pixel; the audit's B1 and B2): 0.06-0.15, 0.15-0.30; B3 read below the diffraction cutoff
only, 0.30-0.38 (f/8 near closest focus, section 7.2 rule 5); the full 0.30-0.50 is also given, for information.
Per tile, channel and band, F = FFT(Hann x (tile - mean)); the second tile of a pair is level-matched to the first:
  cross C(X, Y) = sum Re FX conj(FY)    signal both carry; independent noise averages out
  noise N(X, Y) = 1/2 sum |FX - FY|^2   half the power of the difference
  own   O(X)    = sum |FX|^2
R, G and B powers are summed. Ratios are per tile, then the median over the class with a 95 % bootstrap over tiles.

Measures, furnace (A) over held (B) reported as A over B:
  halves: detail amplitude sqrt(C(Fo, Fe) / C(Ho, He)) (the audit's unit: cross-spectrum of independent halves);
          noise N(Fo, Fe) / N(Ho, He) on dark and smooth tiles.
  finished picture (full renders), each against the other arm's independent halves:
          S_F = C(F, Ho) C(F, He) / C(Ho, He),  S_H = C(H, Fo) C(H, Fe) / C(Fo, Fe)
          detail amplitude sqrt(S_F / S_H) on textured tiles; own noise n_X = O(X) - S_X on dark and smooth tiles
          (noise at matched transfer: the signal each render carries is removed before its noise is read).
Nulls:
  halves of one stack: Ho over He and Fo over Fe by the finished-picture formulas (references the other stack's halves);
  placebo arms (Fo, He) against (Ho, Fe): each mixes one furnace and one held half, so any real difference between
          the stacks cancels; what remains is the estimator's spread from odd and even planes, registration across
          captures and tile sampling.
How each can be fooled: C counts anything deterministic in both renders as detail (demosaic leaks, restoration halos,
the same glint); a focus difference between captures lowers C between them and so lowers the reading of whichever
render is referenced to the other capture's halves; N and n hold anything that differs between the two renders
besides noise (focus offset of odd and even planes, drift), so on texture they overstate noise: noise is read on dark
and smooth tiles only.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

SCR = pathlib.Path('C:/strehl-scratch/impl/hold-picture')
OUT = SCR / 'out'
TIL = SCR / 'tiles'
REF = 'H'
TAGS = ['H', 'F', 'Ho', 'He', 'Fo', 'Fe']
T = 256
GROUND_FRAC = 0.08
BANDS = [(0.06, 0.15), (0.15, 0.30), (0.30, 0.38), (0.30, 0.50)]
BNAME = ['B1 0.06-0.15', 'B2 0.15-0.30', 'B3 0.30-0.38', 'B3 full 0.30-0.50']
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
FY, FX = f1[:, None] * np.ones((1, T)), f1[None, :] * np.ones((T, 1))
HANN = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in BANDS]


DIRS = {'Ho': 'H-odd', 'He': 'H-even', 'Fo': 'F-odd', 'Fe': 'F-even'}


def load(tag):
    m = tifffile.imread(str(OUT / DIRS.get(tag, tag) / 'master.tiff'), maxworkers=4)
    return m[..., :3].astype(np.float32)


def luma(img):
    return img.mean(2)


def grid(h, w):
    return [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]


def fit_affine(ref_l, l, pts):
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
                rms=float(np.sqrt(np.mean(res[keep] ** 2))), global_bin8=g0.tolist(),
                median_shift_yx=[float(np.median(R[:, 2])), float(np.median(R[:, 3]))])


def shift_at(aff, y, x):
    p = np.array([1.0, y + T / 2, x + T / 2])
    return float(p @ aff['cy']), float(p @ aff['cx'])


def cut(img, aff, y, x):
    sy, sx = shift_at(aff, y, x)
    iy, ix = int(np.round(sy)), int(np.round(sx))
    fy, fx = sy - iy, sx - ix
    if y + iy < 0 or x + ix < 0:
        return None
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
        c.append(((hp ** 2).mean() / max(lvl, 1e-6) ** 2, y, x))
    c.sort()
    return [(y, x) for _, y, x in c[-n:]]


def geometry(tag):
    p = TIL / ('%s.geom.json' % tag)
    if p.exists():
        return json.loads(p.read_text())
    TIL.mkdir(parents=True, exist_ok=True)
    ref_img = load(REF)
    ref_l = luma(ref_img)
    if tag == REF:
        aff = dict(cy=[0.0, 0.0, 0.0], cx=[0.0, 0.0, 0.0], n=0, of=0, rms=0.0, global_bin8=[0, 0],
                   median_shift_yx=[0.0, 0.0], scale=[1.0, 1.0, 1.0], ref=REF)
        p.write_text(json.dumps(aff, indent=1))
        return aff
    img = load(tag)
    aff = fit_affine(ref_l, luma(img), textured_points(ref_l))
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
    aff['ref'] = REF
    p.write_text(json.dumps(aff, indent=1))
    return aff


def select():
    """Tiles on H's grid; classes on the mean of all six renders. Shared detail = cross power of the furnace halves'
    mean with the held halves' mean in B2 over level squared: noise-free in expectation, favouring neither stack."""
    ref_img = load(REF)
    h, w = ref_img.shape[:2]
    pts = grid(h, w)
    acc = {}
    for t in TAGS:
        g = geometry(t)
        img = load(t)
        k = np.array(g['scale'], np.float32)
        slot = {'Fo': 0, 'Fe': 0, 'Ho': 1, 'He': 1}.get(t, 2)
        for y, x in pts:
            c = cut(img, g, y, x)
            if c is None:
                continue
            e = acc.setdefault((y, x), [np.zeros((T, T, 3), np.float32) for _ in range(3)] + [0])
            e[slot] += c / k
            e[3] += 1
        del img
        print('geometry', t, {k2: g[k2] for k2 in ('n', 'of', 'rms', 'scale', 'median_shift_yx')}, flush=True)
    rows = []
    ring = MASKS[1]
    for (y, x), e in acc.items():
        if e[3] != len(TAGS):
            continue
        a = (e[0] / 2).mean(2)
        b = (e[1] / 2).mean(2)
        lvl = float(sum(v.mean() for v in e[:3]) / len(TAGS))
        Fa = np.fft.fft2((a - a.mean()) * HANN)
        Fb = np.fft.fft2((b - b.mean()) * HANN)
        hb = float((Fa[ring] * np.conj(Fb[ring])).real.sum() / max(lvl, 1e-9) ** 2)
        lo = float((Fa[MASKS[0]] * np.conj(Fb[MASKS[0]])).real.sum() / max(lvl, 1e-9) ** 2)
        rows.append(dict(y=y, x=x, level=lvl, texture=hb, texture_b1=lo))
    lv = np.array([r['level'] for r in rows])
    top = np.percentile(lv, 99)
    for r in rows:
        r['subject'] = bool(r['level'] > GROUND_FRAC * top)
        r['ground'] = bool(r['level'] < 0.01 * top)
    subj = [r for r in rows if r['subject']]
    sl = np.array([r['level'] for r in subj])
    st = np.array([r['texture'] for r in subj])
    l33 = np.percentile(sl, 33.3)
    t33, t90 = np.percentile(st, [33.3, 90.0])
    for r in rows:
        r['dark'] = bool(r['subject'] and r['level'] <= l33)
        r['smooth'] = bool(r['subject'] and r['texture'] <= t33)
        r['textured'] = bool(r['subject'] and r['texture'] >= t90)
    meta = dict(ref=REF, chosen_on=TAGS, ground_frac=GROUND_FRAC, top_level=float(top), tiles_total=len(rows),
                subject=len(subj), ground=int(sum(r['ground'] for r in rows)),
                dark=int(sum(r['dark'] for r in rows)), smooth=int(sum(r['smooth'] for r in rows)),
                textured=int(sum(r['textured'] for r in rows)),
                thresholds=dict(level33=l33, texture33=t33, texture90=t90))
    (TIL / 'tiles.json').write_text(json.dumps(dict(meta=meta, tiles=rows), indent=0))
    print(json.dumps(meta, indent=1))


def extract():
    sel = json.loads((TIL / 'tiles.json').read_text())
    keep = [r for r in sel['tiles'] if r['subject'] or r['ground']]
    for t in TAGS:
        p = TIL / ('%s.npy' % t)
        if p.exists():
            continue
        g = geometry(t)
        img = load(t)
        k = np.array(g['scale'], np.float32)
        out = np.stack([cut(img, g, r['y'], r['x']) / k for r in keep])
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


def bandsum(P):
    return np.stack([P[..., m].sum(-1) for m in MASKS], -1)


def terms(t1, t2, F1=None, F2=None, key=None):
    """-> N, C, O1, O2 summed over R, G, B: (n, bands). Second tile level-matched and registered to the first."""
    Fa, la = spectra(t1) if F1 is None else F1
    Fb, lb = spectra(t2) if F2 is None else F2
    g = (la / np.maximum(lb, 1e-12))[..., None, None]
    Fb = Fb * g
    key = key or (t1, t2)
    if key not in _SH:
        La, Lb = Fa.mean(1), Fb.mean(1)
        sh = np.zeros((Fa.shape[0], 2))
        for i in range(Fa.shape[0]):
            if not np.isfinite(La[i]).all() or np.abs(La[i]).sum() == 0:
                continue
            v, _, _ = phase_cross_correlation(La[i], Lb[i], space='fourier', upsample_factor=20, normalization=None)
            sh[i] = v if np.hypot(*v) <= 1.0 else 0.0
        _SH[key] = sh
    sh = _SH[key]
    Fb = Fb * np.exp(-2j * np.pi * (FY[None] * sh[:, 0, None, None] + FX[None] * sh[:, 1, None, None]))[:, None].astype(np.complex64)
    N = 0.5 * bandsum(np.abs(Fa - Fb) ** 2).sum(1)
    C = bandsum((Fa * np.conj(Fb)).real).sum(1)
    O1 = bandsum(np.abs(Fa) ** 2).sum(1)
    O2 = bandsum(np.abs(Fb) ** 2).sum(1)
    return N, C, O1, O2


def stat(v, boot=1000, seed=2):
    v = v[np.isfinite(v)]
    if len(v) < 3:
        return [float('nan')] * 3 + [int(len(v))]
    rng = np.random.default_rng(seed)
    j = rng.integers(0, len(v), (boot, len(v)))
    b = np.median(v[j], 1)
    return [float(np.median(v)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)), int(len(v))]


def fmt(s):
    return '%.3f [%.3f, %.3f]' % tuple(s[:3])


def ratio_amp(a, b):
    with np.errstate(all='ignore'):
        return np.where((a > 0) & (b > 0), np.sqrt(a / b), np.nan)


def signal_vs(X, r1, r2):
    """T_X^2 S per tile and band: C(X, r1) C(X, r2) / C(r1, r2), the references independent of X."""
    _, c1, OX, _ = terms(X, r1)
    _, c2, _, _ = terms(X, r2)
    _, c12, _, _ = terms(r1, r2)
    with np.errstate(all='ignore'):
        S = np.where(c12 > 0, c1 * c2 / c12, np.nan)
    return S, OX


def report(name, amp, noise, cls, res):
    d = {}
    for cname in ('textured',):
        d['detail_amp_' + cname] = [stat(amp[cls[cname], k]) for k in range(len(BANDS))]
    for cname in ('dark', 'smooth'):
        d['noise_' + cname] = [stat(noise[cls[cname], k]) for k in range(len(BANDS))]
    res[name] = d
    print('%s' % name)
    print('   detail amp, textured (n=%d)  %s' % (cls['textured'].sum(), '  '.join(fmt(s) for s in d['detail_amp_textured'])))
    for cname in ('dark', 'smooth'):
        print('   noise power, %-7s (n=%d)  %s' % (cname, cls[cname].sum(), '  '.join(fmt(s) for s in d['noise_' + cname])))
    return d


def halves_compare(name, A, B, cls, res):
    """A, B: (half1, half2) of each arm. Detail sqrt(C_A / C_B); noise N_A / N_B."""
    NA, CA, _, _ = terms(*A)
    NB, CB, _, _ = terms(*B)
    with np.errstate(all='ignore'):
        return report(name, ratio_amp(CA, CB), NA / NB, cls, res)


def full_compare(name, X, refX, Y, refY, cls, res):
    """X over Y, each against the given independent reference halves."""
    SX, OX = signal_vs(X, *refX)
    SY, OY = signal_vs(Y, *refY)
    with np.errstate(all='ignore'):
        nX, nY = OX - SX, OY - SY
        return report(name, ratio_amp(SX, SY), nX / nY, cls, res)


def plants(cls, res):
    """Controls on the operators. (1) White noise added to Fo: N(Fo, Fe) must rise by half the added power, C must not
    move. (2) A [1 2 1] blur on Fo and Fe: C(Fo, Fe) must fall by the blur's squared transfer, the halves' detail
    reading must fall to about its amplitude. (3) Flat-ROI: on ground and smooth tiles the cross power is the detail
    measure; it must read near zero against own power, where own power (a gradient-energy measure) reads the noise."""
    r = {}
    Fo, lo = spectra('Fo')
    Fe, le = spectra('Fe')
    N0, C0, _, _ = terms('Fo', 'Fe')
    a = np.load(TIL / 'Fo.npy', mmap_mode='r')
    m = cls['smooth']
    sig = float(np.median(np.sqrt(N0[m, 2] / (3 * (HANN ** 2).sum() * MASKS[2].sum()))))
    rng = np.random.default_rng(7)
    Fn = np.empty_like(Fo)
    Pn = np.zeros((Fo.shape[0], len(BANDS)))
    for i in range(Fo.shape[0]):
        for c in range(3):
            t = np.asarray(a[i, :, :, c], np.float64)
            n = rng.normal(0, sig, t.shape)
            Fn[i, c] = np.fft.fft2((t + n - (t + n).mean()) * HANN)
            Pn[i] += [(np.abs(np.fft.fft2((n - n.mean()) * HANN)[mm]) ** 2).sum() for mm in MASKS]
    N1, C1, _, _ = terms('Fo', 'Fe', F1=(Fn, lo), key=('Fo', 'Fe'))
    exp_N = (N0 + 0.5 * Pn) / N0
    for cname in ('smooth', 'textured'):
        mm = cls[cname]
        r['noise_plant_' + cname] = dict(noise_read=[stat(N1[mm, k] / N0[mm, k]) for k in range(len(BANDS))],
                                         noise_expected=[float(np.median(exp_N[mm, k])) for k in range(len(BANDS))],
                                         cross_read=[stat(C1[mm, k] / C0[mm, k]) for k in range(len(BANDS))])
    H = (0.5 + 0.5 * np.cos(2 * np.pi * FY)) * (0.5 + 0.5 * np.cos(2 * np.pi * FX))
    _, C2, _, _ = terms('Fo', 'Fe', F1=(Fo * H, lo), F2=(Fe * H, le), key=('Fo', 'Fe'))
    mm = cls['textured']
    r['blur_plant_textured'] = dict(cross_read=[stat(C2[mm, k] / C0[mm, k]) for k in range(len(BANDS))],
                                    expected_H2=[float(np.mean(H[M] ** 2)) for M in MASKS])
    # the blurred furnace halves against the held halves: the halves' detail reading must fall, to about |H|
    NB, CB, _, _ = terms('Ho', 'He')
    r['blur_plant_detail_reading'] = [stat(ratio_amp(C2, CB)[mm, k]) for k in range(len(BANDS))]
    r['unplanted_detail_reading'] = [stat(ratio_amp(C0, CB)[mm, k]) for k in range(len(BANDS))]
    # flat ROI
    for cname in ('ground', 'smooth', 'textured'):
        mm = cls[cname]
        if mm.sum() < 3:
            continue
        Nh, Ch, Oh1, Oh2 = terms('Ho', 'He')
        r['flat_roi_' + cname] = dict(cross_over_own=[stat(Ch[mm, k] / (0.5 * (Oh1 + Oh2))[mm, k]) for k in range(len(BANDS))],
                                      n=int(mm.sum()))
    res['controls'] = r
    print('control: white noise added to Fo (sigma %.3g)' % sig)
    for cname in ('smooth', 'textured'):
        x = r['noise_plant_' + cname]
        print('  %-9s noise read %s | expected %s | cross read %s' % (
            cname, ' '.join('%.3f' % s[0] for s in x['noise_read']), ' '.join('%.3f' % v for v in x['noise_expected']),
            ' '.join('%.3f' % s[0] for s in x['cross_read'])))
    x = r['blur_plant_textured']
    print('control: [1 2 1] blur on Fo and Fe, textured: cross read %s | |H|^2 mean %s' % (
        ' '.join('%.3f' % s[0] for s in x['cross_read']), ' '.join('%.3f' % v for v in x['expected_H2'])))
    print('  halves detail reading, blurred furnace over held %s (unplanted %s)' % (
        ' '.join('%.3f' % s[0] for s in r['blur_plant_detail_reading']),
        ' '.join('%.3f' % s[0] for s in r['unplanted_detail_reading'])))
    for cname in ('ground', 'smooth', 'textured'):
        if 'flat_roi_' + cname in r:
            x = r['flat_roi_' + cname]
            print('  flat ROI %-8s (n=%d) cross / own power, held halves: %s' % (
                cname, x['n'], '  '.join(fmt(s) for s in x['cross_over_own'])))


def measure(out):
    sel = json.loads((TIL / 'tiles.json').read_text())
    tiles = [r for r in sel['tiles'] if r['subject'] or r['ground']]
    cls = {k: np.array([t[k] for t in tiles]) for k in ('ground', 'subject', 'dark', 'smooth', 'textured')}
    res = dict(meta=sel['meta'], bands=BANDS, classes={k: int(v.sum()) for k, v in cls.items()},
               geometry={t: json.loads((TIL / ('%s.geom.json' % t)).read_text()) for t in TAGS})
    print('bands', BNAME, '; classes', res['classes'])
    plants(cls, res)
    print('-- nulls')
    full_compare('null_Ho_over_He', 'Ho', ('Fo', 'Fe'), 'He', ('Fo', 'Fe'), cls, res)
    full_compare('null_Fo_over_Fe', 'Fo', ('Ho', 'He'), 'Fe', ('Ho', 'He'), cls, res)
    halves_compare('null_placebo_(Fo,He)_over_(Ho,Fe)', ('Fo', 'He'), ('Ho', 'Fe'), cls, res)
    print('-- furnace over held')
    halves_compare('halves_F_over_H', ('Fo', 'Fe'), ('Ho', 'He'), cls, res)
    full_compare('finished_F_over_H', 'F', ('Ho', 'He'), 'H', ('Fo', 'Fe'), cls, res)
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'select':
        select()
    elif sys.argv[1] == 'extract':
        extract()
    elif sys.argv[1] == 'measure':
        measure(sys.argv[2])
    else:
        raise SystemExit(__doc__)
