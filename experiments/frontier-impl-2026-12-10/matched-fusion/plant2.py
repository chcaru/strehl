"""The repaired planted-truth harness for F2 (criterion 0), after the review of 01b930ef4.

    python -I plant2.py gen <dir> <variant> [...]     write a variant's planted planes, truth and meta
    python -I plant2.py score <dir> <variant> [...]   score the fold outputs (from the Rust test plant_fold)
    python -I plant2.py calib                         print the scene's calibration in the protocol's bands

The plant (everything periodic on a 512 x 512 photosite grid, so a filter by frequency is exact):
- Scene: a Gaussian random field, amplitude spectrum f^-g (1 - f/fc)^2 to 0.49 cycles/photosite, texture rms
  0.3 of a 229 DN mean; g and fc fitted so that one plane at focus carries the butterfly's noise over signal in
  the protocol's crisp bands, 8.1e-4 / 1.0e-2 / 0.33 (B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50), with white noise
  of one variance (fold.md criterion 0; the review's calibration defect).
- Through focus: amplitude exp(-(k - D)^2 / 2 s(f)^2), s(f) from the butterfly's measured law (fusion.md 3.3:
  EW = 1.003 / (nu (1 - nu)), nu = f / 0.670, s = EW / sqrt(pi)). Flat depth: exact per frequency. Rough depth
  (2.5 planes rms, correlation about 24 px): 24 frequency bins, attenuated locally (not a blur across depth).
- Realism (fold.md's plant and the review's list): each plane shifted by a placement error of 0.03 px rms
  (not compensated), its level by a flux wander of 0.4 % rms, and resampled at its own sub-pixel phase: the
  scene displaced by a uniform phase in [0, 1) px, the noise added, then the photosite image pulled back by
  that phase with the Catmull-Rom kernel (the gather's), so the noise is resampled too.
- Unequal planes (the variant "mixed"): the 1 s dense stack's mix, 46 % of planes at 4 times the variance and
  softened (a 0.5 px Gaussian, one shot of four), 42 % at 1.5 times, the rest at 1; the fold is given the
  nominal variance, as today.
- Sub-stacks (the variant "dense"): 161 planes at a quarter-plane spacing, four interleaved sub-stacks of the
  plant's step, for criterion 0b.

Scores (fold.md: error against the planted scene after the best gain per tile and ring): green at every
photosite, 128 px tiles (16), 0.03 cycles/photosite rings, crisp bands; arm over A0, B1 / B2 / B3. Also the
whole-image 0.02 ring score. Controls computed here: the oracle (the matched filter with the true transfer,
sum H Y / sum H^2, by FFT on the planes, flat depth only), the A0 blurred by a 0.5 px Gaussian, and the
near-mean from the Rust fold (the lifted planes at exponent 0.05).
"""
import functools
import json
import pathlib
import sys

import numpy as np

N = 512
W = N // 2
MEAN = 229.0
PLANES = 41
D_FLAT = 20.37
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))
TARGET = (8.1e-4, 1.0e-2, 0.33)

fy = np.fft.fftfreq(N)[:, None]
fx = np.fft.fftfreq(N)[None, :]
FR = np.hypot(fy, fx)


def width(f):
    nu = np.clip(f / 0.670, 1e-3, 0.999)
    return 1.003 / (nu * (1.0 - nu)) / np.sqrt(np.pi)


def amp_spectrum(g, fc):
    a = np.where((FR > 0.02) & (FR < 0.49), np.maximum(FR, 1e-3) ** -g * np.clip(1 - FR / fc, 0, None) ** 2, 0.0)
    return a


def band_sum(p2d):
    return np.array([p2d[(FR >= lo) & (FR < hi)].sum() for lo, hi in BANDS])


@functools.lru_cache(maxsize=1)
def calib():
    """Fit g, fc: the band signal ratios the targets ask for with white noise."""
    area = band_sum(np.ones((N, N)))
    best = None
    for g in np.arange(0.4, 2.01, 0.02):
        for fc in np.arange(0.52, 1.5, 0.02):
            s = band_sum(amp_spectrum(g, fc) ** 2)
            nsr = area / s
            nsr = nsr / nsr[2] * TARGET[2]
            err = np.log(nsr[0] / TARGET[0]) ** 2 + np.log(nsr[1] / TARGET[1]) ** 2
            if best is None or err < best[0]:
                best = (err, g, fc, nsr)
    return best


def scene_field(g, fc, seed):
    rng = np.random.default_rng(seed)
    a = amp_spectrum(g, fc)
    z = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))) * a
    img = np.fft.ifft2(z).real
    img *= 0.3 * MEAN / img.std()
    return np.fft.fft2(img)


def noise_sigma(Fs):
    """The per-photosite noise sd that puts one in-focus plane at the target B3 noise over signal."""
    p = np.abs(Fs) ** 2 / (N * N)
    sig3 = band_sum(p)[2]
    area3 = band_sum(np.ones((N, N)))[2]
    return np.sqrt(TARGET[2] * sig3 / area3)


def shift(img, dy, dx):
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (fy * dy + fx * dx))).real


def cr_weights(t):
    """Catmull-Rom taps for a fractional position t in [0, 1): samples at -1, 0, 1, 2."""
    t2, t3 = t * t, t * t * t
    return np.array([-0.5 * t3 + t2 - 0.5 * t, 1.5 * t3 - 2.5 * t2 + 1, -1.5 * t3 + 2 * t2 + 0.5 * t, 0.5 * t3 - 0.5 * t2])


def cr_pull(img, dy, dx):
    """Value at (y + dy, x + dx) by separable Catmull-Rom, periodic: the gather's pull."""
    out = img
    for axis, d in ((0, dy), (1, dx)):
        i0 = int(np.floor(d))
        w = cr_weights(d - i0)
        acc = np.zeros_like(out)
        for j, wj in enumerate(w):
            acc += wj * np.roll(out, -(i0 + j - 1), axis=axis)
        out = acc
    return out


def rough_depth(seed):
    rng = np.random.default_rng(seed)
    z = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))) * np.exp(-(FR * 24) ** 2 / 2) * (FR > 0)
    d = np.fft.ifft2(z).real
    return D_FLAT + 2.5 * d / d.std()


def make_planes(Fs, sigma, depth, ks, rng, real=True, mix=None):
    """Green photosite images of the planes at focus positions ks."""
    out = []
    bins = None
    if not np.isscalar(depth):
        edges = np.linspace(0.02, 0.49, 25)
        bins = []
        for lo, hi in zip(edges[:-1], edges[1:]):
            m = (FR >= lo) & (FR < hi)
            bins.append((width(0.5 * (lo + hi)), np.fft.ifft2(Fs * m).real))
    for j, k in enumerate(ks):
        if bins is None:
            H = np.exp(-(k - depth) ** 2 / (2 * width(FR) ** 2))
            img = MEAN + np.fft.ifft2(Fs * H).real
        else:
            img = MEAN + sum(np.exp(-(k - depth) ** 2 / (2 * s * s)) * b for s, b in bins)
        v = 1.0
        if mix is not None:
            v = mix[j]
            if v >= 4.0:
                img = MEAN + np.fft.ifft2(np.fft.fft2(img - MEAN) * np.exp(-2 * np.pi ** 2 * 0.25 * FR ** 2)).real
        if real:
            img = MEAN + (img - MEAN) * (1 + 0.004 * rng.normal())
            img = shift(img, *(0.03 * rng.normal(size=2)))
            ph = rng.uniform(0, 1, size=2)
            img = shift(img, ph[0], ph[1])
            img = img + sigma * np.sqrt(v) * rng.normal(size=(N, N))
            # `shift` moved the content by +ph (img(y) = scene(y - ph)); the gather pulls it back at y + ph.
            img = cr_pull(img, ph[0], ph[1])
        else:
            img = img + sigma * np.sqrt(v) * rng.normal(size=(N, N))
        out.append(img.astype(np.float32))
    return out


VARIANTS = {
    # name: (noise multiplier on the calibrated sigma, depth, realism, mix, spacing, subs)
    'flat': (1.0, 'flat', True, None, 1.0, 1),
    'rough': (1.0, 'rough', True, None, 1.0, 1),
    'bright-flat': (0.1, 'flat', True, None, 1.0, 1),
    'bright-rough': (0.1, 'rough', True, None, 1.0, 1),
    'dim-flat': (3.16, 'flat', True, None, 1.0, 1),
    'mixed-flat': (1.0, 'flat', True, 'mix', 1.0, 1),
    'ideal-flat': (1.0, 'flat', False, None, 1.0, 1),
    # almost no noise, no realism: the bias of an arm alone
    'clean-flat': (0.01, 'flat', False, None, 1.0, 1),
    'dense-flat': (1.0, 'flat', True, None, 0.25, 4),
    # no scene: the noise unit's control (the fold's mean e / u must read about 1 at every level)
    'noise-flat': (1.0, 'flat', True, None, 1.0, 1),
}


def gen(d, name):
    _, g, fc, _ = calib()
    nm, dep, real, mix, spacing, subs = VARIANTS[name]
    Fs = scene_field(g, fc, 7)
    sigma = noise_sigma(Fs) * nm
    if name == 'noise-flat':
        Fs = Fs * 0.0
    rng = np.random.default_rng(1234 + sum(map(ord, name)))
    depth = D_FLAT if dep == 'flat' else rough_depth(11)
    total = int(round(40 / spacing)) + 1
    ks = [i * spacing for i in range(total)]
    mixv = None
    if mix:
        r = np.random.default_rng(5).uniform(size=total)
        mixv = np.where(r < 0.46, 4.0, np.where(r < 0.88, 1.5, 1.0))
    planes = make_planes(Fs, sigma, depth, ks, rng, real, mixv)
    out = d / name
    out.mkdir(parents=True, exist_ok=True)
    truth = (MEAN + np.fft.ifft2(Fs).real).astype(np.float32)
    truth.tofile(out / 'truth.f32')
    (np.full((N, N), D_FLAT) if np.isscalar(depth) else depth).astype(np.float32).tofile(out / 'depth.f32')
    for r in range(subs):
        sel = [j for j in range(total) if j % subs == r]
        stack = np.stack([planes[j] for j in sel])
        stack.tofile(out / ('planes-s%d.f32' % r))
        (out / ('ks-s%d.txt' % r)).write_text(''.join('%r\n' % ks[j] for j in sel))
        (out / ('mix-s%d.txt' % r)).write_text(''.join('%r\n' % (1.0 if mixv is None else float(mixv[j])) for j in sel))
    meta = {'name': name, 'g': g, 'fc': fc, 'sigma': float(sigma), 'var_luma': float(sigma ** 2 / 2), 'ks': ks,
            'subs': subs, 'depth': dep, 'real': real, 'mix': None if mixv is None else mixv.tolist(), 'n': N}
    (out / 'meta.json').write_text(json.dumps(meta))
    (out / 'var.txt').write_text('%r %d %d\n' % (float(sigma ** 2 / 2), len([j for j in range(total) if j % subs == 0]), subs))
    # one plane's noise over signal at focus, crisp bands (the calibration's check)
    sp = band_sum(np.abs(Fs) ** 2 / (N * N))
    print(name, 'g %.2f fc %.2f sigma %.3f DN; one plane noise/signal B1/B2/B3: %s' % (
        g, fc, sigma, ' / '.join('%.2e' % x for x in sigma ** 2 * band_sum(np.ones((N, N))) / sp)), flush=True)


# ---------------- scoring ----------------
def ring_err(est, truth, T, width_r, starts):
    fyT = np.fft.fftfreq(T)[:, None]
    fxT = np.fft.fftfreq(T)[None, :]
    fr = np.hypot(fyT, fxT)
    edges = np.arange(0.0, 0.5 + 1e-9, width_r)
    lab = np.digitize(fr, edges) - 1
    nr = len(edges) - 1
    centre = 0.5 * (edges[:-1] + edges[1:])
    bor = np.array([next((b for b, (lo, hi) in enumerate(BANDS) if lo <= f < hi), -1) for f in centre])
    ok = (lab >= 0) & (lab < nr)
    win = np.outer(np.hanning(T), np.hanning(T))
    err, sig = np.zeros(3), np.zeros(3)
    for y in starts:
        for x in starts:
            a, t = est[y:y + T, x:x + T], truth[y:y + T, x:x + T]
            Fa = np.fft.fft2((a - a.mean()) * win)
            Ft = np.fft.fft2((t - t.mean()) * win)
            tt = np.bincount(lab[ok], (np.abs(Ft) ** 2)[ok], nr)
            ee = np.bincount(lab[ok], (np.abs(Fa) ** 2)[ok], nr)
            te = np.bincount(lab[ok], (Fa * np.conj(Ft)).real[ok], nr)
            e = tt - np.where(ee > 0, te * te / np.maximum(ee, 1e-300), 0)
            for b in range(3):
                err[b] += e[bor == b].sum()
                sig[b] += tt[bor == b].sum()
    return err, sig


def tring(est, truth):
    return ring_err(est, truth, 128, 0.03, [0, 128, 256, 384])


def oracle(d, meta):
    ks = meta['ks']
    planes = np.fromfile(d / 'planes-s0.f32', dtype='<f4').reshape(len(ks), N, N).astype(np.float64)
    s = width(FR)
    num = np.zeros((N, N), complex)
    den = np.zeros((N, N))
    for k, y in zip(ks, planes):
        H = np.exp(-(k - D_FLAT) ** 2 / (2 * s * s))
        num += H * np.fft.fft2(y)
        den += H * H
    num[0, 0] = den[0, 0] = 1.0
    out = np.fft.ifft2(num / den).real
    return out + MEAN - out.mean()


def gblur(img, s):
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2 * np.pi ** 2 * s * s * FR ** 2)).real


def score(d, name):
    v = d / name
    meta = json.loads((v / 'meta.json').read_text())
    truth = np.fromfile(v / 'truth.f32', dtype='<f4').reshape(N, N).astype(np.float64)
    arms = {}
    for f in sorted(v.glob('out-s0-*.f32')):
        arms[f.stem[len('out-s0-'):]] = np.fromfile(f, dtype='<f4').reshape(N, N).astype(np.float64)
    a0 = arms['a0']
    arms['blur 0.5 px (must fail)'] = gblur(a0, 0.5)
    if meta['depth'] == 'flat' and meta['subs'] == 1:
        arms['oracle (must pass)'] = oracle(v, meta)
    e0, sig = tring(a0, truth)
    rows = {}
    print('\n%s: A0 error over signal per tile and ring, B1 / B2 / B3: %s' % (
        name, ' / '.join('%.2e' % x for x in e0 / sig)))
    print('| arm | error over A0, per tile and ring, B1 / B2 / B3 |')
    print('| --- | --- |')
    for a, est in arms.items():
        e, _ = tring(est, truth)
        rows[a] = (e / e0).tolist()
        print('| %s | %s |' % (a, ' / '.join('%.3f' % x for x in rows[a])))
    res = {'name': name, 'meta': {k: meta[k] for k in ('g', 'fc', 'sigma', 'depth', 'real')},
           'a0_err_over_signal': (e0 / sig).tolist(), 'rows': rows}
    if meta['subs'] == 4:
        res['zerob'] = zerob(v, truth)
    (v / 'score.json').write_text(json.dumps(res, indent=1))


def zerob(v, truth):
    """fold.md criterion 0b on the planted sub-stacks (zerob.py's statistic on 128 px tiles and 0.03 rings),
    next to each arm's true error (tring, sub-stack 0)."""
    T = 128
    fyT = np.fft.fftfreq(T)[:, None]
    fxT = np.fft.fftfreq(T)[None, :]
    fr = np.hypot(fyT, fxT)
    edges = np.arange(0.0, 0.5 + 1e-9, 0.03)
    lab = np.digitize(fr, edges) - 1
    nr = len(edges) - 1
    centre = 0.5 * (edges[:-1] + edges[1:])
    bor = np.array([next((b for b, (lo, hi) in enumerate(BANDS) if lo <= f < hi), -1) for f in centre])
    ok = (lab >= 0) & (lab < nr)
    win = np.outer(np.hanning(T), np.hanning(T))
    names = sorted({f.stem.split('-', 2)[2] for f in v.glob('out-s*-*.f32')})
    est = {(r, a): np.fromfile(v / ('out-s%d-%s.f32' % (r, a)), dtype='<f4').reshape(N, N).astype(np.float64)
           for r in range(4) for a in names}
    for r in range(4):
        est[(r, 'blur')] = gblur(est[(r, 'a0')], 0.5)
    names.append('blur')

    def spec(img):
        return [np.fft.fft2((img[y:y + T, x:x + T] - img[y:y + T, x:x + T].mean()) * win)
                for y in range(0, N, T) for x in range(0, N, T)]

    S = {k: spec(e) for k, e in est.items()}
    X = lambda p, q: sum(np.bincount(lab[ok], (a * np.conj(b)).real[ok], nr) for a, b in zip(S[p], S[q]))
    A = lambda p: sum(np.bincount(lab[ok], (np.abs(a) ** 2)[ok], nr) for a in S[p])
    out = {}
    e0, _ = tring(est[(0, 'a0')], truth)
    print('criterion 0b on the plant (offsets 1, 2, 3 quarter planes), B3: noise removed, not-noise part; truth')
    for a in names:
        if a == 'a0':
            continue
        e, _ = tring(est[(0, a)], truth)
        per = {}
        for d in (1, 2, 3):
            tot = [np.zeros(nr) for _ in range(5)]
            for r in range(4 - d):
                p, q = r, r + d
                s0, sa = X((p, 'a0'), (q, 'a0')), X((p, a), (q, a))
                n0 = 0.5 * (A((p, 'a0')) + A((q, 'a0'))) - s0
                na = 0.5 * (A((p, a)) + A((q, a))) - sa
                xm = X((p, a), (q, 'a0'))
                for i, x in enumerate((s0, sa, n0, na, xm)):
                    tot[i] += x
            s0, sa, n0, na, xm = tot
            row = {}
            for b in range(3):
                sel = (bor == b) & (s0 > 0) & (sa > 0)
                nmt = float((na[sel] * s0[sel] / sa[sel]).sum() / n0[sel].sum())
                nn = 1.0 - xm[sel] ** 2 / (s0[sel] * sa[sel])
                row['B%d' % (b + 1)] = {'noise_removed': 1 - nmt, 'not_noise': float((nn * s0[sel]).sum() / n0[sel].sum())}
            per[d] = row
        out[a] = {'zerob': per, 'truth_over_a0': (e / e0).tolist()}
        b3 = [per[d]['B3'] for d in (1, 2, 3)]
        verdict = all(x['not_noise'] < x['noise_removed'] for x in b3)
        print('  %s: %s; truth B1/B2/B3 %s; 0b says %s' % (
            a, ', '.join('%.3f / %.3f' % (x['noise_removed'], x['not_noise']) for x in b3),
            ' / '.join('%.3f' % x for x in out[a]['truth_over_a0']), 'pass' if verdict else 'fail'))
    return out


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'calib':
        err, g, fc, nsr = calib()
        print('g %.2f fc %.2f, noise/signal ratios with B3 at the target: %s' % (g, fc, nsr))
    else:
        d = pathlib.Path(sys.argv[2])
        for name in sys.argv[3:]:
            (gen if cmd == 'gen' else score)(d, name)
