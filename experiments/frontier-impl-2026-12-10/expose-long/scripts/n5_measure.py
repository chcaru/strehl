"""Lane expose-long, night 5: the beetle's arms measured on the rendered linear masters.

  python n5_measure.py reduce <out.npz>     per tile, tag and pair: ring sums of cross, noise and own power
  python n5_measure.py report <in.npz> <out.json>

Instrument: lane pair's (masters.py: affine placement on textured tiles, per-channel exposure scale, Hann window,
per-tile level match, residual sub-pixel registration), applied without tile files: each master is read through a
memory map. Every tile of every render is registered to A1's (the reference) by phase correlation at 1/20 px,
a shift over 1 px read as a failed estimate and not applied.

Tiles: 256 px on A1's grid, chosen once, on the mean of the six default A and B renders (both arms equally), before
any ratio: subject = level over 0.08 of the 99th percentile; dark = darkest third of the subject; smooth (the flat
ROI) = lowest third of shared detail (the cross power of A's mean with B's mean, 0.15-0.30 cycles/px, over level
squared); textured = top fifth of shared detail. Each tile's depth: the contrast-weighted median focus of A1's depth
map under it, and its distance d to the nearest step-20 plane.

Bands (cycles/px of the master): B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.38 (below the beetle's DERIVED green cutoff,
0.38-0.40, restore-gear.md R9). Powers are R + G + B.
  N(X, Y) = 1/2 sum |F_X - g F_Y|^2, C(X, Y) = sum Re F_X conj(g F_Y), O(X) = sum |F_X|^2 (g: level match).
"""
import itertools
import json
import pathlib
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

import masters as ms

SCR = pathlib.Path('C:/strehl-scratch/impl/expose-long/n5')
OUT = SCR / 'out'
GEO = SCR / 'geom'
T = 256
BANDS = [(0.06, 0.15), (0.15, 0.30), (0.30, 0.38)]
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
FY, FX = f1[:, None] * np.ones((1, T)), f1[None, :] * np.ones((T, 1))
HANN = np.hanning(T)[:, None] * np.hanning(T)[None, :]
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in BANDS]
REF = 'A1'
DEFAULTS = ['A1', 'A2', 'A3', 'B1', 'B2', 'B3']
TAGS = DEFAULTS + ['C1', 'C2', 'D1', 'D3', 'P', 'D1-off', 'D3-off', 'C1-off', 'A1-nr', 'B1-nr', 'A2-nr', 'A3-nr',
                   'B2-nr', 'B3-nr']
A0, STEP_A, B0, STEP_B = 62599, 9, 62599, 20


def geometry(tag):
    p = GEO / ('%s.geom.json' % tag)
    if p.exists():
        return json.loads(p.read_text())
    ref = tifffile.memmap(str(OUT / REF / 'master.tiff'))
    ref_l = np.asarray(ref, np.float32).mean(2)
    img = tifffile.memmap(str(OUT / tag / 'master.tiff'))
    if tag == REF:
        aff = dict(cy=[0.0, 0.0, 0.0], cx=[0.0, 0.0, 0.0], n=0, of=0, rms=0.0)
    else:
        aff = ms.fit_affine(ref_l, np.asarray(img, np.float32).mean(2), ms.textured_points(ref_l))
    h, w = ref_l.shape
    rat, lv = [], []
    for y, x in ms.grid(h, w):
        a = np.asarray(ref[y:y + T, x:x + T], np.float32).reshape(-1, 3).mean(0)
        b = ms.cut(img, aff, y, x)
        if b is None:
            continue
        rat.append(b.reshape(-1, 3).mean(0) / np.maximum(a, 1e-9))
        lv.append(a.mean())
    rat, lv = np.array(rat), np.array(lv)
    aff['scale'] = np.median(rat[lv > np.percentile(lv, 60)], 0).tolist()
    GEO.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(aff, indent=1))
    print('geometry', tag, 'rms %.3f' % aff['rms'], aff['n'], 'of', aff['of'], 'scale', ['%.3f' % s for s in aff['scale']],
          flush=True)
    return aff


def spectra(t):
    """t: (T, T, 3) -> F (3, T, T), level (3,)"""
    lv = t.reshape(-1, 3).mean(0)
    F = np.stack([np.fft.fft2((t[..., c] - lv[c]) * HANN) for c in range(3)])
    return F, lv


def ringsum(P):
    return np.array([P[..., m].sum(-1) for m in MASKS]).T  # (3, bands) for P (3, T, T)


def select(maps, geos):
    h, w = maps[REF].shape[:2]
    pts = ms.grid(h, w)
    ring = (FR >= 0.15) & (FR < 0.30)
    rows = []
    for y, x in pts:
        cuts = {t: ms.cut(maps[t], geos[t], y, x) for t in DEFAULTS}
        if any(c is None for c in cuts.values()):
            continue
        cuts = {t: c / np.array(geos[t]['scale'], np.float32) for t, c in cuts.items()}
        a = np.mean([cuts[t] for t in DEFAULTS[:3]], 0).mean(2)
        b = np.mean([cuts[t] for t in DEFAULTS[3:]], 0).mean(2)
        lvl = float(np.mean([c.mean() for c in cuts.values()]))
        Fa = np.fft.fft2((a - a.mean()) * HANN)
        Fb = np.fft.fft2((b - b.mean()) * HANN)
        rows.append(dict(y=y, x=x, level=lvl, texture=float((Fa[ring] * np.conj(Fb[ring])).real.sum() / max(lvl, 1e-9) ** 2)))
    top = np.percentile([r['level'] for r in rows], 99)
    subj = [r for r in rows if r['level'] > 0.08 * top]
    lv = np.array([r['level'] for r in subj])
    tx = np.array([r['texture'] for r in subj])
    l33, t33, t80 = np.percentile(lv, 33.3), np.percentile(tx, 33.3), np.percentile(tx, 80)
    dep = tifffile.imread(str(OUT / REF / 'result.depth.tif'), key=0)
    con = tifffile.imread(str(OUT / REF / 'result.depth.tif'), key=1)
    cell = 16  # 8 plane px of 2 sensor px
    for r in subj:
        r['dark'] = bool(r['level'] <= l33)
        r['smooth'] = bool(r['texture'] <= t33)
        r['textured'] = bool(r['texture'] >= t80)
        cy0, cx0 = r['y'] // cell, r['x'] // cell
        d = dep[cy0:cy0 + T // cell, cx0:cx0 + T // cell].ravel()
        c = con[cy0:cy0 + T // cell, cx0:cx0 + T // cell].ravel()
        ok = c > 0
        if ok.sum() >= 16:
            o = np.argsort(d[ok])
            cw = np.cumsum(c[ok][o])
            z = A0 + STEP_A * float(d[ok][o][np.searchsorted(cw, cw[-1] / 2)])
            r['z'] = z
            r['d_b'] = float(abs(z - B0 - STEP_B * round((z - B0) / STEP_B)))
            r['confident_cells'] = int(ok.sum())
        else:
            r['z'] = None
            r['d_b'] = None
            r['confident_cells'] = int(ok.sum())
    meta = dict(tiles=len(subj), dark=int(sum(r['dark'] for r in subj)), smooth=int(sum(r['smooth'] for r in subj)),
                textured=int(sum(r['textured'] for r in subj)), thresholds=[l33, t33, t80], top=top)
    print('selected', meta, flush=True)
    return subj, meta


def reduce(outp):
    geos = {t: geometry(t) for t in TAGS if (OUT / t / 'master.tiff').exists()}
    tags = list(geos)
    maps = {t: tifffile.memmap(str(OUT / t / 'master.tiff')) for t in tags}
    tiles, meta = select(maps, geos)
    pairs = list(itertools.combinations(tags, 2))
    n = len(tiles)
    O = np.zeros((n, len(tags), 3, len(BANDS)))
    C = np.zeros((n, len(pairs), 3, len(BANDS)))
    N = np.zeros((n, len(pairs), 3, len(BANDS)))
    LV = np.zeros((n, len(tags), 3))
    SH = np.zeros((n, len(tags), 2))
    for i, r in enumerate(tiles):
        Fs = {}
        for t in tags:
            c = ms.cut(maps[t], geos[t], r['y'], r['x']) / np.array(geos[t]['scale'], np.float32)
            Fs[t] = spectra(c.astype(np.float64))
        La = Fs[REF][0].mean(0)
        for j, t in enumerate(tags):
            F, lv = Fs[t]
            if t != REF:
                v, _, _ = phase_cross_correlation(La, F.mean(0), space='fourier', upsample_factor=20, normalization=None)
                v = v if np.hypot(*v) <= 1.0 else np.zeros(2)
                F = F * np.exp(-2j * np.pi * (FY * v[0] + FX * v[1]))[None]
                Fs[t] = (F, lv)
                SH[i, j] = v
            O[i, j] = ringsum(np.abs(F) ** 2)
            LV[i, j] = lv
        for k, (a, b) in enumerate(pairs):
            Fa, la = Fs[a]
            Fb, lb = Fs[b]
            g = (la / np.maximum(lb, 1e-12))[:, None, None]
            Gb = Fb * g
            C[i, k] = ringsum((Fa * np.conj(Gb)).real)
            N[i, k] = ringsum(0.5 * np.abs(Fa - Gb) ** 2)
        if i % 50 == 0:
            print('tile', i, 'of', n, flush=True)
    np.savez(outp, O=O, C=C, N=N, LV=LV, SH=SH, tags=np.array(tags), pairs=np.array(pairs),
             tiles=json.dumps(tiles), meta=json.dumps(meta), geos=json.dumps(geos))
    print('wrote', outp)


# ------------------------------------------------------------------------------------------------------------ report
class R:
    def __init__(self, path):
        z = np.load(path, allow_pickle=False)
        self.O, self.C, self.N = z['O'].sum(2), z['C'].sum(2), z['N'].sum(2)  # R + G + B
        self.CG, self.NG = z['C'][:, :, 1], z['N'][:, :, 1]
        self.tags = list(z['tags'])
        self.pairs = [tuple(p) for p in z['pairs']]
        self.tiles = json.loads(str(z["tiles"]))
        self.meta = json.loads(str(z['meta']))
        self.geos = json.loads(str(z['geos']))
        self.SH = z['SH']
        t = self.tiles
        self.cls = {k: np.array([r[k] for r in t]) for k in ('dark', 'smooth', 'textured')}
        db = np.array([np.nan if r['d_b'] is None else r['d_b'] for r in t])
        self.cls['near'] = self.cls['textured'] & (db < 5)
        self.cls['far'] = self.cls['textured'] & (db >= 5)
        self.cls['subject'] = np.ones(len(t), bool)

    def c(self, a, b):
        if (a, b) in self.pairs:
            return self.C[:, self.pairs.index((a, b))]
        return self.C[:, self.pairs.index((b, a))]

    def n(self, a, b):
        k = self.pairs.index((a, b)) if (a, b) in self.pairs else self.pairs.index((b, a))
        return self.N[:, k]


def boot(f, m, nb=1000, seed=5):
    """f(idx) -> per-band value, pooled over the tiles idx; median-free pooled ratio with a tile bootstrap."""
    idx = np.nonzero(m)[0]
    v = f(idx)
    rng = np.random.default_rng(seed)
    bs = np.array([f(rng.choice(idx, len(idx))) for _ in range(nb)])
    lo, hi = np.percentile(bs, [2.5, 97.5], 0)
    return [[float(v[k]), float(lo[k]), float(hi[k])] for k in range(len(v))]


def arm_terms(r, arm):
    """Within an arm of repeats: mean noise over its pairs, mean cross over its pairs (per tile, band)."""
    ps = list(itertools.combinations(arm, 2))
    return np.mean([r.n(*p) for p in ps], 0), np.mean([r.c(*p) for p in ps], 0)


def cross_arm(r, A, B):
    return np.mean([r.c(a, b) for a in A for b in B], 0)


def fmt(v):
    return '  '.join('%.3f [%.3f, %.3f]' % tuple(x) for x in v)


def report(path, outp):
    r = R(path)
    res = dict(meta=r.meta, bands=BANDS, geoms={t: dict(rms=g['rms'], n=g['n'], of=g['of'], scale=g['scale'])
                                                  for t, g in r.geos.items()},
               classes={k: int(v.sum()) for k, v in r.cls.items()})
    print('bands', BANDS, 'classes', res['classes'])
    A, B = ['A1', 'A2', 'A3'], ['B1', 'B2', 'B3']

    # 0. Controls on the instrument (A's repeats): white noise planted is not possible on ring sums, so the
    # operator checks are lane pair's and expose-long's on the same code; here: the noise of a repeat pair must
    # not depend on which pair (the null below), and cross power must exceed zero on texture.
    # 1. The null: within each arm, every repeat pair's noise against the arm's mean, and every capture's
    # transfer against the other two.
    null = {}
    AN, BN = [a + '-nr' for a in A], [b + '-nr' for b in B]
    have_nr = all(t in r.tags for t in AN + BN)
    for name, arm in (('A', A), ('B', B)) + ((('A-nr', AN), ('B-nr', BN)) if have_nr else ()):
        nA, cA = arm_terms(r, arm)
        d = {}
        for cl in ('smooth', 'dark', 'textured'):
            m = r.cls[cl]
            d['noise_pair_over_arm_' + cl] = {
                '%s-%s' % p: boot(lambda i, p=p: r.n(*p)[i].sum(0) / nA[i].sum(0), m) for p in itertools.combinations(arm, 2)}
        for x in arm:
            o = [y for y in arm if y != x]
            m = r.cls['textured']
            d['transfer_' + x] = boot(lambda i, x=x, o=o: np.sqrt((0.5 * (r.c(x, o[0]) + r.c(x, o[1])))[i].sum(0)
                                                                  / r.c(*o)[i].sum(0)), m)
        null[name] = d
        print('null, arm %s:' % name)
        for k, v in d.items():
            if isinstance(v, dict):
                for kk, vv in v.items():
                    print('  %-34s %-6s %s' % (k, kk, fmt(vv)))
            else:
                print('  %-41s %s' % (k, fmt(v)))
    res['null'] = null

    # 2. B over A, arm level (all in one session): noise from within-arm repeats, detail as B's transfer
    # (cross-arm cross power over A's within-arm cross power), signal over noise.
    def between(Bs, As, label):
        nA, cA = arm_terms(r, As)
        nB, cB = arm_terms(r, Bs) if len(Bs) > 1 else (None, None)
        x = cross_arm(r, As, Bs)
        out = {}
        for cl in ('smooth', 'dark', 'textured', 'near', 'far'):
            m = r.cls[cl]
            if m.sum() < 5:
                continue
            d = dict(transfer=boot(lambda i: np.sqrt(np.clip(x[i].sum(0), 0, None) / cA[i].sum(0)), m))
            if nB is not None:
                d['noise'] = boot(lambda i: nB[i].sum(0) / nA[i].sum(0), m)
                d['noise_matched'] = boot(lambda i: (nB[i].sum(0) / nA[i].sum(0)) / (x[i].sum(0) / cA[i].sum(0)), m)
                d['snr'] = boot(lambda i: (cB[i].sum(0) / nB[i].sum(0)) / (cA[i].sum(0) / nA[i].sum(0)), m)
            out[cl] = d
        print('%s: B = %s over A = %s' % (label, Bs, As))
        for cl, d in out.items():
            for k, v in d.items():
                print('  %-9s %-13s %s' % (cl, k, fmt(v)))
        res[label] = dict(A=As, B=Bs, classes=out)
        return out

    between(B, A, 'B_over_A')
    if have_nr:
        between(BN, AN, 'B_over_A_restoration_off')
    # The settled half: the subject drifted about 14 px over the session, fastest at the start (A1, B1 first);
    # A2, A3 (8 min apart) and B2, B3 (16 min apart) are the quietest repeats.
    between(['B2', 'B3'], ['A2', 'A3'], 'B_over_A_settled')
    if have_nr:
        between(['B2-nr', 'B3-nr'], ['A2-nr', 'A3-nr'], 'B_over_A_settled_restoration_off')
    # leave-one-out nulls at arm level: one A capture read as if it were the other arm
    for x in A:
        o = [y for y in A if y != x]
        between([x], o, 'null_%s_as_arm' % x)
    if all(t in r.tags for t in ('C1', 'C2')):
        between(['C1', 'C2'], B, 'C_over_B')
        between(['C1', 'C2'], A, 'C_over_A')
    if 'A1-nr' in r.tags and 'B1-nr' in r.tags:
        # restoration's lift on each arm, same capture on over off, through an independent partner
        for x, partner in (('A1', 'A2'), ('B1', 'B2')):
            m = r.cls['textured']
            v = boot(lambda i: np.sqrt(r.c(x, partner)[i].sum(0) / r.c(x + '-nr', partner)[i].sum(0)), m)
            ms_ = r.cls['smooth']
            w = boot(lambda i: np.sqrt(r.c(x, partner)[i].sum(0) / r.c(x + '-nr', partner)[i].sum(0)), ms_)
            res['lift_' + x] = dict(textured=v, smooth=w)
            print('restoration lift %s over %s-nr through %s: textured %s | smooth %s' % (x, x, partner, fmt(v), fmt(w)))
    if all(t in r.tags for t in ('D1', 'D3', 'P', 'D1-off', 'D3-off')):
        for a, b in (('D1', 'D1-off'), ('D3', 'D3-off'), ('D1', 'D3'), ('P', 'D1')):
            m = r.cls['textured']
            for cl in ('textured', 'smooth'):
                m = r.cls[cl]
                v = boot(lambda i: np.sqrt(np.clip(r.c(a, 'A1')[i].sum(0), 0, None) / r.c(b, 'A1')[i].sum(0)), m)
                res['%s_over_%s_%s' % (a, b, cl)] = v
                print('%s over %s, transfer through A1, %s: %s' % (a, b, cl, fmt(v)))
    pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'reduce':
        reduce(sys.argv[2])
    else:
        report(sys.argv[2], sys.argv[3])
