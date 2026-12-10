"""Colour-focus lane: an emulated pyramid fold on a registered crop, with the red and blue weights taken
four ways.

  python fold_arms.py <registered .npz> <out prefix> --dr D_R --db D_B [--levels 6] [--white W]
                      [--fringe-plant 0.5] [--noise-gain g --noise-read r]

Offsets D are in PLANES of the cube's order (index k + D is where the colour is sharp when green is
sharp at index k; fractional). Arms:
  shared    today's rule: every colour takes green's weight of the same plane.
  shifted   colour c of plane k takes green's weight of plane k - D_c (linear between planes; green
            weights that would fall past either end of the stack go to the end plane).
  own       each colour elects on its own band energy and noise floor.
  placebo   shifted with the offsets reversed.

The fold (an emulation, not the engine's code; the arms share everything but the weight source):
Burt-Adelson Laplacian pyramid of each registered plane and colour at full resolution; per level the
squared green coefficient (G = (Ga + Gb) / 2) smoothed with the 5-tap binomial, a floor of
gate (2) x the modelled noise power of the level (white noise of the injected model pushed through the
same pyramid), weight = (excess / floor)^p with p = 8 for the four finest levels, 5.6 and 4 below, the
plain mean where no plane clears the floor; the residual low-pass is weighted by the coarsest level's
weights. No pooled evidence, no ensemble gate, no hull clamp, no site lift.

Scoring uses two independent folds, of the even-index and of the odd-index planes (each with the
offsets halved), so that noise does not count as detail: signal = Re cross-power of the two, noise =
mean auto-power - signal, per colour and band (B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px) on the
whole crop (Hann window), contrast units. Chroma fringe: the signal power of (c / mean - G / mean) in
0.05-0.25 cy/px (a fringe is common to both halves; real colour detail counts too). ``--fringe-plant``
shifts red by that many px in the shared arm as the metric's control. The full fold (all planes) is
written per arm for crops.
"""
import argparse
import json

import pathlib
import sys

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import register_crops as rc  # noqa: E402

K5 = np.array([1, 4, 6, 4, 1], np.float32) / 16.0
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))
GATE = 2.0


def smooth(a):
    k = K5.astype(a.dtype) if a.dtype == np.float64 else K5
    return ndimage.convolve1d(ndimage.convolve1d(a, k, axis=-1, mode='nearest'), k, axis=-2, mode='nearest')


def reduce(a):
    return smooth(a)[..., ::2, ::2]


def expand(a, shape):
    up = np.zeros(a.shape[:-2] + tuple(shape), np.float32)
    up[..., ::2, ::2] = a
    return 4.0 * smooth(up)


def laplacian(a, levels):
    """a (..., H, W) -> list of levels (finest first) + residual low-pass last."""
    out = []
    cur = a.astype(np.float32)
    for _ in range(levels):
        nxt = reduce(cur)
        out.append(cur - expand(nxt, cur.shape[-2:]))
        cur = nxt
    out.append(cur)
    return out


def collapse(pyr):
    cur = pyr[-1]
    for lev in reversed(pyr[:-1]):
        cur = lev + expand(cur, lev.shape[-2:])
    return cur


def exponent(level, levels):
    # coarsest -> finest: 4, 5.6, 7.84, 8, 8, ... (ARCHITECTURE 5a)
    from_coarse = levels - 1 - level
    return min(4.0 * 1.4 ** from_coarse, 8.0)


def level_noise_gain(levels, size=256, seed=0):
    """Variance of each Laplacian level's smoothed square per unit white-noise variance: mean of L^2."""
    rng = np.random.default_rng(seed)
    n = rng.normal(size=(4, size, size)).astype(np.float32)
    pyr = laplacian(n, levels)
    return [float((p ** 2).mean()) for p in pyr[:-1]]


def weights_from(pyr_luma, var_luma_pyr, levels):
    """pyr_luma[l]: (P, h, w) coefficients; var_luma_pyr[l]: (P, h, w) modelled noise power of the level.
    -> list per level of (P, h, w) unnormalised weights (0 where under the floor)."""
    W = []
    for l in range(levels):
        e = smooth(pyr_luma[l] ** 2).astype(np.float64)
        floor = GATE * var_luma_pyr[l].astype(np.float64)
        ex = np.maximum(e - floor, 0)
        r = ex / np.maximum(floor, 1e-20)
        p = exponent(l, levels)
        W.append(np.exp(np.clip(p * np.log(np.maximum(r, 1e-30)), -80, 80)) * (ex > 0))
    return W


def shift_weights(W, d):
    """W (P, h, w) of green -> the weight colour c's plane k takes: green's of plane k - d (linear in the
    plane axis). Green weights that map past the last or before the first plane go to the end plane."""
    P = W.shape[0]
    out = np.zeros_like(W)
    for j in range(P):          # green plane j gives its weight to colour plane j + d
        t = j + d
        t0 = int(np.floor(t))
        f = t - t0
        for idx, share in ((t0, 1 - f), (t0 + 1, f)):
            if share <= 0:
                continue
            out[min(max(idx, 0), P - 1)] += share * W[j]
    return out


NOISE_SHARE = []
LAST_SHARES = {}


def fold(pyrs, Wsets, levels):
    """pyrs[c][l]: (P, h, w); Wsets[c][l]: (P, h, w). -> (C, H, W)."""
    out = []
    for c in range(len(pyrs)):
        merged = []
        for l in range(levels):
            w = Wsets[c][l]
            den = w.sum(0)
            num = (w * pyrs[c][l]).sum(0)
            mean = pyrs[c][l].mean(0)
            if l < 2:
                # the share of one frame's noise variance left in the fused coefficient: sum w^2 / (sum w)^2
                # (1 / frames where the plain mean is taken); its mean over the crop, per colour and level
                g = np.where(den > 0, (w * w).sum(0) / np.maximum(den, 1e-30) ** 2, 1.0 / w.shape[0])
                NOISE_SHARE.append((c, l, float(g.mean())))
            merged.append(np.where(den > 0, num / np.maximum(den, 1e-30), mean))
        w = Wsets[c][levels - 1]
        wb = reduce(w.astype(np.float64))
        den = wb.sum(0)
        num = (wb * pyrs[c][levels]).sum(0)
        merged.append(np.where(den > 0, num / np.maximum(den, 1e-30), pyrs[c][levels].mean(0)))
        out.append(collapse(merged))
    return np.stack(out)


def run_arms(cube, dr, db, levels, gain, read, comp=None):
    """cube (P, 4 [R, Ga, Gb, B], S, S) -> dict arm -> (3 [R, G, B], S, S)."""
    R, G, B = cube[:, 0], 0.5 * (cube[:, 1] + cube[:, 2]), cube[:, 3]
    chans = [R, G, B]
    pyrs = [laplacian(c, levels) for c in chans]
    ng = level_noise_gain(levels)
    # modelled per-pixel variance (DN^2) of each colour, pushed down the pyramid as a Gaussian pyramid
    varc = [gain * np.maximum(R, 0) + read ** 2, 0.5 * (gain * np.maximum(G, 0) + read ** 2), gain * np.maximum(B, 0) + read ** 2]
    varp = []
    for v in varc:
        lv, cur = [], v.astype(np.float32)
        for l in range(levels):
            lv.append(cur * ng[l])      # white noise: level variance = gain[l] x local variance
            cur = reduce(cur)
        varp.append(lv)
    WG = weights_from(pyrs[1], varp[1], levels)
    shares = {}

    def do(name, pyr_set, wsets):
        start = len(NOISE_SHARE)
        img = fold(pyr_set, wsets, levels)
        shares[name] = {('RGB'[c], l): v for c, l, v in NOISE_SHARE[start:]}
        return img

    out = {'shared': do('shared', pyrs, [WG, WG, WG])}
    # one arm at a time: the weight sets are the memory
    out['shifted'] = do('shifted', pyrs, [[shift_weights(w, dr) for w in WG], WG, [shift_weights(w, db) for w in WG]])
    out['own'] = do('own', pyrs, [weights_from(pyrs[0], varp[0], levels), WG, weights_from(pyrs[2], varp[2], levels)])
    out['placebo'] = do('placebo', pyrs, [[shift_weights(w, -dr) for w in WG], WG, [shift_weights(w, -db) for w in WG]])
    if comp:
        # by component: the own band (c - s G) takes green's weights shifted by the OWN band's offset; the
        # green-band light in the channel (s G) keeps green's weights. Returned as the own bands alone; the
        # caller places them on green (the own band's lateral colour, not the mixture's) and adds s x fused
        # green. ``component0`` is its control: the same split and placement with the weights NOT shifted,
        # so component against component0 is the election alone and component0 against shared is what
        # registering the own band by itself is worth (the engine's STREHL_CA_COMPONENTS).
        dro, dbo, sr, sb = comp
        pR = [pyrs[0][l] - sr * pyrs[1][l] for l in range(levels + 1)]
        pB = [pyrs[2][l] - sb * pyrs[1][l] for l in range(levels + 1)]
        out['component0'] = do('component0', [pR, pyrs[1], pB], [WG, WG, WG])
        out['component'] = do('component', [pR, pyrs[1], pB], [[shift_weights(w, dro) for w in WG], WG, [shift_weights(w, dbo) for w in WG]])
    LAST_SHARES.clear()
    LAST_SHARES.update(shares)
    return out


def band_powers(a, b):
    """Two images (S, S), contrast units -> per band: cross (signal), auto mean."""
    S = a.shape[-1]
    win = np.outer(np.hanning(S), np.hanning(S))
    ma, mb = a.mean(), b.mean()
    m = 0.5 * (ma + mb)
    fa = np.fft.fft2((a - ma) * win)
    fb = np.fft.fft2((b - mb) * win)
    fy = np.fft.fftfreq(S)[:, None]
    fx = np.fft.fftfreq(S)[None, :]
    fr = np.hypot(fy, fx)
    axis = (np.abs(fy) < 1.5 / S) | (np.abs(fx) < 1.5 / S)
    norm = (win ** 2).sum() * S * S * m * m
    c = (fa * np.conj(fb)).real
    p = 0.5 * (np.abs(fa) ** 2 + np.abs(fb) ** 2)
    out = {}
    for name, (lo, hi) in zip(('B1', 'B2', 'B3'), BANDS):
        sel = (fr >= lo) & (fr < hi) & ~axis
        out[name] = (float(c[sel].sum() / norm), float(p[sel].sum() / norm))
    sel = (fr >= 0.05) & (fr < 0.25) & ~axis
    out['edge'] = (float(c[sel].sum() / norm), float(p[sel].sum() / norm))
    return out


def chroma(img, c):
    """(c / mean - G / mean) of an RGB fold."""
    return img[c] / img[c].mean() - img[1] / img[1].mean() + 1.0     # +1 keeps a unit mean for band_powers


def carry(img, wb, sigma):
    """The colour carry's finish (colour-carry.rs smooth_chroma): red and blue become green plus their
    white-balanced difference from green smoothed with a Gaussian of ``sigma`` px."""
    out = np.array(img, dtype=np.float64)
    for ci, g in ((0, wb[0]), (2, wb[1])):
        out[ci] = (out[1] + ndimage.gaussian_filter(out[ci] * g - out[1], sigma)) / g
    return out


def detail_energy(img, cell):
    """Local energy of an image's detail above about 0.06 cy/px, pooled over a Gaussian cell."""
    d = img - ndimage.gaussian_filter(img, 4.0)
    return ndimage.gaussian_filter(d * d, cell)


def adaptive(shared, shifted, cell, power):
    """Per place, a blend of the shared and the shifted fold of red and of blue by which of the two holds
    more detail energy over a cell (alpha = E_shifted^p / (E_shared^p + E_shifted^p)): the colour's own
    evidence, but one number per cell and two candidates, not one election per coefficient.
    -> (image, mean alpha of red, of blue)."""
    out = np.array(shared, dtype=np.float64)
    alphas = []
    for ci in (0, 2):
        e0 = detail_energy(np.asarray(shared[ci], np.float64), cell)
        e1 = detail_energy(np.asarray(shifted[ci], np.float64), cell)
        al = e1 ** power / (e0 ** power + e1 ** power + 1e-300)
        out[ci] = (1 - al) * shared[ci] + al * shifted[ci]
        alphas.append(float(al.mean()))
    return out, alphas[0], alphas[1]


def score(even, odd):
    out = {}
    for ci, cn in enumerate('RGB'):
        out[cn] = band_powers(even[ci], odd[ci])
    for ci, cn in ((0, 'R-G'), (2, 'B-G')):
        out[cn] = band_powers(chroma(even, ci), chroma(odd, ci))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cube')
    ap.add_argument('out')
    ap.add_argument('--dr', type=float, required=True)
    ap.add_argument('--db', type=float, required=True)
    ap.add_argument('--levels', type=int, default=6)
    ap.add_argument('--noise-gain', type=float, default=0.4040)
    ap.add_argument('--noise-read', type=float, default=1.334)
    ap.add_argument('--fringe-plant', type=float, default=0.5)
    ap.add_argument('--dro', type=float, default=None, help='own-band offset of red, planes (adds the component arm)')
    ap.add_argument('--dbo', type=float, default=None)
    ap.add_argument('--share-r', type=float, default=0.18)
    ap.add_argument('--share-b', type=float, default=0.17)
    ap.add_argument('--cell', type=float, default=16.0, help='adaptive arm: Gaussian sigma of the evidence cell, px')
    ap.add_argument('--alpha-power', type=float, default=4.0)
    ap.add_argument('--carry-sigma', type=float, default=1.0, help='chroma smoothing of the carried-colour finish, px')
    ap.add_argument('--wb', default='2.134,2.256', help='white-balance gains of red and blue against green')
    a = ap.parse_args()
    z = np.load(a.cube)
    cube = z['cube']
    P = cube.shape[0]
    res = {'planes': [int(v) for v in z['planes']], 'dr': a.dr, 'db': a.db, 'levels': a.levels, 'arms': {}}
    comp = (a.dro, a.dbo, a.share_r, a.share_b) if a.dro is not None else None
    half = (a.dro / 2, a.dbo / 2, a.share_r, a.share_b) if comp else None
    full = run_arms(cube, a.dr, a.db, a.levels, a.noise_gain, a.noise_read, comp)
    res['noise_share'] = {name: {'%s L%d' % k: v for k, v in sh.items()} for name, sh in LAST_SHARES.items()}
    ev = run_arms(cube[0::2], a.dr / 2, a.db / 2, a.levels, a.noise_gain, a.noise_read, half)
    od = run_arms(cube[1::2], a.dr / 2, a.db / 2, a.levels, a.noise_gain, a.noise_read, half)
    # lateral colour: each arm's red and blue are placed on its green by one translation + scale + rotation
    # measured on that arm's full fold (what the per-capture refinement would measure on its preview) and
    # applied alike to the full fold and to both halves.
    S = cube.shape[-1]
    centre = np.array([(S - 1) / 2.0, (S - 1) / 2.0])
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float64)
    pts = np.stack([yy.ravel(), xx.ravel()], 1)
    res['lateral'] = {}
    for name in full:
        res['lateral'][name] = {}
        for ci, cn in ((0, 'R'), (2, 'B')):
            cen, U, Q = rc.block_shifts(full[name][1], full[name][ci])
            sol, ok = rc.fit_similarity(cen, U, Q, centre, qmin=0.3)
            resid = U - rc.apply_model(sol, cen, centre)
            res['lateral'][name][cn] = {'t': [float(sol[0]), float(sol[1])], 'scale_ppm': float(sol[2] * 1e6), 'rot_urad': float(sol[3] * 1e6),
                                        'blocks': int(ok.sum()), 'q_median': float(np.median(Q)),
                                        'resid_rms': float(np.sqrt((resid[ok] ** 2).sum(1).mean())) if ok.sum() else None}
            u = rc.apply_model(sol, pts, centre)
            coords = [(pts[:, 0] - u[:, 0]).reshape(S, S), (pts[:, 1] - u[:, 1]).reshape(S, S)]
            for fold_set in (full, ev, od):
                fold_set[name][ci] = ndimage.map_coordinates(fold_set[name][ci].astype(np.float64), coords, order=3, mode='reflect')
    res['adaptive_alpha'] = []
    for fold_set in (full, ev, od):
        fold_set['adaptive'], ar, ab = adaptive(fold_set['shared'], fold_set['shifted'], a.cell, a.alpha_power)
        res['adaptive_alpha'].append([ar, ab])
    if comp:
        for fold_set in (full, ev, od):
            for name in ('component0', 'component'):
                fold_set[name][0] = fold_set[name][0] + a.share_r * fold_set[name][1]
                fold_set[name][2] = fold_set[name][2] + a.share_b * fold_set[name][1]
    for name in full:
        res['arms'][name] = score(ev[name], od[name])
    wb = [float(v) for v in a.wb.split(',')]
    res['carried'] = {name: score(carry(ev[name], wb, a.carry_sigma), carry(od[name], wb, a.carry_sigma)) for name in full}
    # the fringe metric's control: red moved by the plant in both halves of the shared arm
    pe, po = ev['shared'].copy(), od['shared'].copy()
    pe[0] = ndimage.shift(pe[0], (0, a.fringe_plant), order=3, mode='reflect')
    po[0] = ndimage.shift(po[0], (0, a.fringe_plant), order=3, mode='reflect')
    res['arms']['shared+red moved %.2f px' % a.fringe_plant] = score(pe, po)
    np.savez(a.out + '-folds.npz', **{k: v for k, v in full.items()})
    json.dump(res, open(a.out + '.json', 'w'), indent=1)
    base = res['arms']['shared']
    print('planes', P, 'dr', a.dr, 'db', a.db)
    print('%-28s | signal amplitude against shared, R B1/B2/B3 | B B1/B2/B3 | noise power against shared R B3, B B3 | chroma fringe R-G, B-G (signal amplitude, against shared)' % 'arm')
    for name, s in res['arms'].items():
        def amp(c, b):
            v, v0 = s[c][b][0], base[c][b][0]
            return np.sqrt(max(v, 0) / v0) if v0 > 0 else float('nan')

        def noise(c, b):
            n, n0 = s[c][b][1] - s[c][b][0], base[c][b][1] - base[c][b][0]
            return n / n0 if n0 > 0 else float('nan')
        print('%-28s | %.3f %.3f %.3f | %.3f %.3f %.3f | %.2f %.2f | %.3f %.3f' % (
            name, amp('R', 'B1'), amp('R', 'B2'), amp('R', 'B3'), amp('B', 'B1'), amp('B', 'B2'), amp('B', 'B3'),
            noise('R', 'B3'), noise('B', 'B3'), amp('R-G', 'edge'), amp('B-G', 'edge')))
    print('adaptive arm: mean alpha (share taken from the shifted fold) red %.2f blue %.2f (full stack)' % tuple(res['adaptive_alpha'][0]))
    print('share of one frame noise variance left in the fused coefficient (full stack), red level 0 / 1, blue level 0 / 1:')
    for name, sh in res['noise_share'].items():
        print('noise share %-12s R %.4f %.4f | B %.4f %.4f | G %.4f %.4f' % (name, sh['R L0'], sh['R L1'], sh['B L0'], sh['B L1'], sh['G L0'], sh['G L1']))
    cb = res['carried']['shared']
    for name, sc in res['carried'].items():
        def camp(c, b):
            v, v0 = sc[c][b][0], cb[c][b][0]
            return np.sqrt(max(v, 0) / v0) if v0 > 0 else float('nan')
        print('carried %-20s | %.3f %.3f %.3f | %.3f %.3f %.3f | chroma %.3f %.3f' % (
            name, camp('R', 'B1'), camp('R', 'B2'), camp('R', 'B3'), camp('B', 'B1'), camp('B', 'B2'), camp('B', 'B3'),
            camp('R-G', 'edge'), camp('B-G', 'edge')))
    for name in res['lateral']:
        l = res['lateral'][name]
        print('lateral %-8s R t (%.3f, %.3f) px scale %.0f ppm resid %.3f | B t (%.3f, %.3f) scale %.0f ppm resid %.3f' % (
            name, *l['R']['t'], l['R']['scale_ppm'], l['R']['resid_rms'] or float('nan'), *l['B']['t'], l['B']['scale_ppm'], l['B']['resid_rms'] or float('nan')))
    print('shared: signal/noise power R B1 %.1f B2 %.1f B3 %.2f | G %.1f %.1f %.2f | B %.1f %.1f %.2f' % tuple(
        base[c][b][0] / max(base[c][b][1] - base[c][b][0], 1e-30) for c in 'RGB' for b in ('B1', 'B2', 'B3')))


if __name__ == '__main__':
    main()
