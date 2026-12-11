"""Lane p4-proto: the exact assembly in the form the engine will build it (before-the-fold.md P4, step 3):
one small kernel per group, colour and output parity, designed from the members' positions,

    w = inv(C + s2 I) c,   C[i, j] = k(p_i - p_j),   c[i] = k(p_i - q),   sum(w) = 1 (ordinary kriging)

with p_i the positions of the colour's samples inside the support (every member, every site of that colour),
q the output photosite, k the autocorrelation of a band-limited picture and s2 the noise over the signal.

Two priors for k (both radially symmetric, nothing above FCUT = 0.47 cycles/px):
  'flat'  : flat spectrum to the cut (a jinc); s2 = S2_FLAT. The pure band-limited interpolator.
  'prior' : the prototype's prior spectrum (signal over one plane's noise, ea.PRIOR_S); s2 = 1 (one sample's
            noise in the same units). The spatial counterpart of the prototype's Fourier solve (arm c).
  'prior@S': the prototype's prior shape with s2 = S (S < 1 trusts the signal more: less shrinkage at the
            top of the band, nearer the identity at the nominal places).
Support: every sample within R photosites of q.

The design also returns its predicted noise gain (sum of w^2; 1 for a perfect group) and its kriging error
(predicted interpolation error variance over the signal variance).

  python -X faulthandler kernel.py plant <out.json> [--arms prior@0.01:3.5,...]
                                                                    # controls and the support sweep, planted
  python -X faulthandler kernel.py assemble <arm> <prior> <R> [--positions DIR] [--workers 8]
                                                                    # real groups -> SCR/planes/gNN-<arm>-<colour>.npy
"""
import json
import multiprocessing as mp
import pathlib
import sys

import numpy as np
from scipy.special import j0

from common_p4 import ea, SCR

N, P, H2 = ea.N, ea.P, ea.H2
FCUT = ea.FCUT
S2_FLAT = 1e-4
_RHO = np.linspace(0, FCUT, 4001)
_RTAB = np.linspace(0, 16, 6401)


def _ktable(prior):
    prior = prior.split('@')[0]
    if prior == 'flat':
        s = np.ones_like(_RHO)
    else:
        s = np.exp(np.interp(_RHO, ea.PRIOR_F, np.log(ea.PRIOR_S)))
    integrand = s[None, :] * j0(2 * np.pi * _RHO[None, :] * _RTAB[:, None]) * _RHO[None, :]
    k = 2 * np.pi * np.trapezoid(integrand, _RHO, axis=1)
    return k


_KT = {}


def kfun(r, prior):
    if prior not in _KT:
        _KT[prior] = _ktable(prior)
    return np.interp(r, _RTAB, _KT[prior])


def taps(d, st, o, R):
    """Samples within R of the output photosite q = o (+ any even offset): list of (member, site, lattice
    offset dj (y, x)) and their positions relative to q."""
    out, rel = [], []
    J = int(np.ceil(R / 2)) + 2
    for k in range(4):
        for cy, cx in st:
            for jy in range(-J, J + 1):
                for jx in range(-J, J + 1):
                    py = cy - o[0] + 2 * jy + d[k, 0]
                    px = cx - o[1] + 2 * jx + d[k, 1]
                    if py * py + px * px <= R * R:
                        out.append((k, (cy, cx), (jy, jx)))
                        rel.append((py, px))
    return out, np.array(rel, float)


def design(d, st, o, R, prior):
    """-> taps, weights, predicted noise gain (sum w^2), predicted error variance over signal variance."""
    tp, p = taps(d, st, o, R)
    s2 = S2_FLAT if prior == 'flat' else 1.0
    if '@' in prior:                                                # 'prior@0.1': the prior's shape, s2 overridden
        s2 = float(prior.split('@')[1])
    D = np.hypot(p[:, None, 0] - p[None, :, 0], p[:, None, 1] - p[None, :, 1])
    C = kfun(D, prior)
    k0 = float(kfun(np.array(0.0), prior))
    c = kfun(np.hypot(p[:, 0], p[:, 1]), prior)
    n = len(tp)
    if prior == 'flat':
        C = C / k0
        c = c / k0
        k0 = 1.0
    Aug = np.zeros((n + 1, n + 1))
    Aug[:n, :n] = C + s2 * np.eye(n)
    Aug[:n, n] = 1
    Aug[n, :n] = 1
    rhs = np.concatenate([c, [1.0]])
    sol = np.linalg.solve(Aug, rhs)
    w = sol[:n]
    err = float(k0 - w @ c - sol[n]) / k0
    return tp, w, float((w ** 2).sum()), err


def apply(crops, d, st, R, prior):
    """crops (4, N, N) flux-normalised -> picture (N, N) (valid in the centre), the four kernels' noise gains."""
    out = np.zeros((N, N))
    gains = []
    for oy in (0, 1):
        for ox in (0, 1):
            tp, w, g, e = design(d, st, (oy, ox), R, prior)
            gains.append((g, e, len(tp)))
            acc = np.zeros((H2, H2))
            for (k, (cy, cx), (jy, jx)), wi in zip(tp, w):
                acc += wi * np.roll(crops[k][cy::2, cx::2], (-jy, -jx), (0, 1))
            out[oy::2, ox::2] = acc
    return out, gains


def assemble_tile(crops, d, pattern, R, prior):
    crops = [np.asarray(c, float) for c in crops]
    m0 = crops[0].mean()
    crops = [c * (m0 / c.mean()) for c in crops]
    res, info = {}, {}
    for colour in ('green', 'red'):
        img, g = apply(crops, d, ea.sites(pattern, colour), R, prior)
        res[colour] = img[P:N - P, P:N - P].astype(np.float32)
        info[colour] = g
    return res, info


# ----------------------------------------------------------------------------------------------- real groups

def one(args):
    gi, arm, prior, R, pdir = args
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    crops = np.load(SCR / 'crops' / ('g%02d.npy' % gi))
    ds = np.load(pathlib.Path(pdir) / ('g%02d-d.npy' % gi))
    nt = crops.shape[0]
    res = {c: np.zeros((nt, ea.CROP, ea.CROP), np.float32) for c in ('green', 'red')}
    gains = {c: [] for c in ('green', 'red')}
    for t in range(nt):
        o, info = assemble_tile(crops[t], ds[t], meta['pattern'], R, prior)
        for c in res:
            res[c][t] = o[c]
            gains[c].append(info[c])
    for c in res:
        np.save(SCR / 'planes' / ('g%02d-%s-%s.npy' % (gi, arm, c)), res[c])
    return gi, {c: np.mean([[g[0] for g in tl] for tl in gains[c]]).item() for c in gains}, \
        {c: int(np.max([[g[2] for g in tl] for tl in gains[c]])) for c in gains}


def cmd_assemble(arm, prior, R, pdir, workers):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    summary = {}
    with mp.Pool(workers) as pool:
        for gi, gain, ntap in pool.imap_unordered(one, [(g, arm, prior, R, pdir) for g in range(meta['groups'])]):
            summary[gi] = {'noise_gain_mean': gain, 'taps_max': ntap}
            print('g%02d %s %s R %.1f: mean predicted noise gain %s, taps %s' % (gi, arm, prior, R, gain, ntap), flush=True)
    json.dump(summary, open(SCR / 'planes' / ('design-%s.json' % arm), 'w'), indent=1)


# ----------------------------------------------------------------------------------------------- plant

def cmd_plant(outp, specs=None):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    pattern = meta['pattern']
    res = {}
    # control 1: nominal places -> identity, noise gain 1, one tap
    for prior in sorted({sp[0] for sp in specs} if specs else ('flat', 'prior')):
        for colour in ('green', 'red'):
            st = ea.sites(pattern, colour)
            rows = []
            for o in ((0, 0), (0, 1), (1, 0), (1, 1)):
                tp, w, g, e = design(ea.SEQ, st, o, 3.5, prior)
                big = int(np.sum(np.abs(w) > 1e-3))
                rows.append((g, e, big, float(np.abs(w).max())))
            res['nominal-%s-%s' % (prior, colour)] = rows
            print('control, nominal places, %s %s: noise gain %s, taps over 1e-3 %s, largest weight %s' % (
                prior, colour, [round(r[0], 4) for r in rows], [r[2] for r in rows], [round(r[3], 4) for r in rows]), flush=True)
    # control 2: planted scene at real positions, noise-free error and noisy pair score
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:6]
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat'][:12]
    pos = [np.load(SCR / 'fitted' / ('g%02d-d.npy' % g))[tex[0]] for g in range(30)]
    choose = [0, 2, 5, 10, 12, 16, 21, 25, 27, 29]                      # spread of displacements, incl. g10 and g29
    pos = [pos[g] for g in choose]
    rng = np.random.default_rng(7)
    g0 = np.load(SCR / 'crops' / 'g01.npy')
    w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
    lp = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
    truths = []
    for t in tex + flat:
        crops = [np.asarray(c, float) for c in g0[t]]
        tr = {}
        for colour in ('green', 'red', 'blue'):
            img = ea.nominal(crops, ea.sites(pattern, colour))
            mu = img[P:N - P, P:N - P].mean()
            tr[colour] = np.full((N, N), max(mu, 5.0)) if t in flat else mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
        truths.append(tr)
    nt = len(truths)
    arms = {'a': ('nominal', None, None), 'c': ('Fourier exact (prototype)', None, None)}
    if specs:
        for prior, R in specs:
            arms['%s:%.1f' % (prior, R)] = ('kernel, %s, R %.1f' % (prior, R), prior, R)
    else:
        for R in (1.5, 2.5, 3.5, 5.0):
            arms['flat%.1f' % R] = ('kernel, flat prior, R %.1f' % R, 'flat', R)
        for R in (2.5, 3.5, 5.0):
            arms['prior%.1f' % R] = ('kernel, prototype prior, R %.1f' % R, 'prior', R)
    planes = {arm: {c: [np.zeros((nt, ea.CROP, ea.CROP), np.float32) for _ in pos] for c in ('green', 'red')} for arm in arms}
    errs = {arm: {c: [] for c in ('green', 'red')} for arm in arms}
    for g, d in enumerate(pos):
        for t in range(nt):
            crops = ea.plant_members(truths[t], d, pattern, rng)
            o, _ = ea.assemble_tile(crops, d, pattern, False, refine_d=False)
            for c in ('green', 'red'):
                planes['a'][c][g][t] = o['a'][c]
                planes['c'][c][g][t] = o['c'][c]
            for arm, (_, prior, R) in arms.items():
                if prior is None:
                    continue
                o2, _ = assemble_tile(crops, d, pattern, R, prior)
                for c in ('green', 'red'):
                    planes[arm][c][g][t] = o2[c]
        # noise-free error on the first textured tile
        clean = ea.plant_members(truths[0], d, pattern, rng, noise=False)
        oc, _ = ea.assemble_tile(clean, d, pattern, False, refine_d=False)
        trc = {c: truths[0][c][P:N - P, P:N - P] for c in ('green', 'red')}
        for arm, (_, prior, R) in arms.items():
            if prior is None:
                img = {c: oc[arm][c] for c in ('green', 'red')}
            else:
                img, _ = assemble_tile(clean, d, pattern, R, prior)
            for c in ('green', 'red'):
                errs[arm][c].append(ea.band_mean(ea.power(np.asarray(img[c], float) - trc[c])) / ea.band_mean(ea.power(trc[c])))
        print('planted group', choose[g], flush=True)
    ti, fi = list(range(len(tex))), list(range(len(tex), nt))
    pairs = [(i, j) for i in range(len(pos)) for j in range(i + 1, len(pos))]
    res['arms'] = {}
    for arm, (name, prior, R) in arms.items():
        for c in ('green', 'red'):
            sc = ea.score_arm(planes[arm][c], ti, fi, pairs)
            e = np.array(errs[arm][c])
            res['arms'][arm + '-' + c] = {'name': name, 'registered': sc['classes']['all pairs']['registered'], 'flat_control': sc['flat_control'],
                                          'flat_noise': sc['flat_noise_at_median_level'], 'error_over_signal_median': np.median(e, 0).tolist(),
                                          'error_over_signal_max': e.max(0).tolist()}
    for c in ('green', 'red'):
        print('==', c)
        base = np.array(res['arms']['a-' + c]['flat_noise'])
        for arm, (name, prior, R) in arms.items():
            r = res['arms'][arm + '-' + c]
            print('  %-36s registered %s | noise-free error/signal median %s max %s | flat noise over nominal %s' % (
                name, ' / '.join('%.2f' % v for v in r['registered']), ' / '.join('%.1e' % v for v in r['error_over_signal_median']),
                ' / '.join('%.1e' % v for v in r['error_over_signal_max']), ' / '.join('%.3f' % v for v in np.array(r['flat_noise']) / base)), flush=True)
    res['plant_groups'] = choose
    json.dump(res, open(outp, 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'plant':
        opt = dict(zip(sys.argv[3::2], sys.argv[4::2]))
        specs = [(x.split(':')[0], float(x.split(':')[1])) for x in opt['--arms'].split(',')] if '--arms' in opt else None
        cmd_plant(sys.argv[2], specs)
    elif sys.argv[1] == 'assemble':
        opt = dict(zip(sys.argv[5::2], sys.argv[6::2]))
        cmd_assemble(sys.argv[2], sys.argv[3], float(sys.argv[4]), opt.get('--positions', str(SCR / 'fitted')), int(opt.get('--workers', 8)))
