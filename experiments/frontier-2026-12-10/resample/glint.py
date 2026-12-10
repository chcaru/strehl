"""Resample lane E2: ringing beside real glints, by kernel, against an exact gather of the same samples.

  python glint.py <base.npz> <tier.npz> <y0> <x0> [--size 1024] [--out results/x.json] [--crops <dir>]

Scene. A real high-dynamic-range patch T in the base group's units: the base group's green where it is
below 0.4 of the pin, the short group's green times the measured exposure ratio where the base (3 x 3
maximum) is above 0.7 of it, a smooth ramp between; the short group is first moved onto the base's
lattice by the exact Fourier shift of their measured offset. T is what the lens put on the sensor,
sampled once per photosite, glints unclipped.

Truth without an interpolator. A first version scored against the Fourier (sinc) evaluation of T; a
sinc rings as 1 / distance around glints that are 25 x the pin, so it is not a truth there (every
compact kernel then "errs" by 0.8 rms). Instead T is used as a scene twice as fine as a simulated
sensor: T is low-passed by the ratio of two diffraction transfers (cutoff 0.52 -> 0.26 cycles per fine
sample, so the coarse frames are band-limited against their own lattice as the real frames are
against theirs), then averaged over 2 x 2 fine samples (the coarse photosite) at the four possible
offsets. C00 is the frame; C10, C01, C11 are the SAME scene sampled half a coarse photosite away in y,
x and both: the exact answer of a gather at phase (0.5, 0), (0, 0.5), (0.5, 0.5), the worst phases.

What the engine gathers. The base frame holds B = min(C00, pin) (clipped) and the companion holds C00
(unclipped). Each is gathered at the half-photosite positions, then fused per output sample with the
hand-over ramp on the gathered base. The truth is C10 / C01 / C11.

Reported per kernel, on the ring of output samples 1 to 8 px from a glint core (truth at or above the
pin) whose own truth is below the pin:
  base path      K(B) against min(E(T), pin) where the truth is below half the pin (the base is used)
  companion path K(T) against E(T) on the whole ring
  fused          the hand-over of K(B) and K(T) against E(T)
as counts of samples darker than 0.25 / 0.10 of the truth ("notches"; truth at least 8 sigma of the
frame's noise so that noise is not counted), brighter than 1.5x, the summed deficit below a quarter of
the truth in truth units, and the rms relative error. Guards: `+pin` gathers with Catmull-Rom wherever
a pinned base sample lies within 4 source px (ramp to 6 px); `+ratio` is the fix-round glint rule
(largest of the samples within `reach` px over the smallest of the four nearest, ramp 2 to 8) blending
to Catmull-Rom.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage
from skimage.registration import phase_cross_correlation

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kern  # noqa: E402

PIN = 16383 - 512 - 2
GAIN, READ = 0.4040, 1.334


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def scene(base, tier, verbose=True):
    mid = (base > 2000) & (base < 9000) & (tier > 8)
    k = float(np.median(base[mid] / tier[mid]))
    lim = 0.4 * PIN
    n = base.shape[0]
    hann = np.outer(np.hanning(n), np.hanning(n))
    a, b = np.minimum(base, lim), np.minimum(tier * k, lim)
    sh, _, _ = phase_cross_correlation((a - a.mean()) * hann, (b - b.mean()) * hann, upsample_factor=100, normalization=None)
    # a(p) ~ b(p - sh): evaluate the tier at p - sh
    tk = kern.shift_fft(tier, -sh[0], -sh[1]) * k
    w = smooth((ndimage.maximum_filter(base, 3) - 0.4 * PIN) / (0.3 * PIN))
    T = (1 - w) * base + w * tk
    if verbose:
        print('exposure ratio %.2f; short group offset (%+.3f, %+.3f) px; hand-over weight > 0 on %.2f %% of the patch; T max %.0f DN = %.1f x pin' % (
            k, sh[0], sh[1], 100 * (w > 0).mean(), T.max(), T.max() / PIN))
    return T, k


def handover(Bg, Cg):
    w = smooth((ndimage.maximum_filter(Bg, 3) - 0.5 * PIN) / (0.25 * PIN))
    return (1 - w) * Bg + w * Cg


def ratio_mix(src, ypos, xpos, reach):
    """The fix-round glint rule on the source lattice: m in [0, 1], 1 = Catmull-Rom."""
    hi = ndimage.maximum_filter(src, 2 * reach + 1)
    lo = ndimage.minimum_filter(src, footprint=np.ones((2, 2)), origin=(-1, -1))   # the cell's four samples
    iy = np.clip(np.floor(ypos).astype(int), 0, src.shape[0] - 2)
    ix = np.clip(np.floor(xpos).astype(int), 0, src.shape[1] - 2)
    h = hi[np.ix_(iy, ix)]
    l = lo[np.ix_(iy, ix)]
    t = 2 * 4 ** ((np.arange(8) + 0.5) / 8)
    nn = sum((h > np.maximum(l, 0) * ti) for ti in t)
    return np.where(l <= 0, 1.0, nn / 8.0)


def mtf(x):
    x = np.clip(x, 0, 1)
    return (2 / np.pi) * (np.arccos(x) - x * np.sqrt(1 - x * x))


def coarse_frames(T, fc_in=0.52, fc_out=0.26):
    fy = np.fft.fftfreq(T.shape[0])[:, None]
    fx = np.fft.rfftfreq(T.shape[1])[None, :]
    fr = np.hypot(fy, fx)
    R = np.where(fr < fc_out, mtf(fr / fc_out) / np.maximum(mtf(fr / fc_in), 1e-6), 0.0)
    L = np.fft.irfft2(np.fft.rfft2(T) * R, T.shape)
    out = {}
    for oy in (0, 1):
        for ox in (0, 1):
            v = L[oy:, ox:]
            h, w = (v.shape[0] // 2) * 2, (v.shape[1] // 2) * 2
            out[(oy, ox)] = v[:h, :w].reshape(h // 2, 2, w // 2, 2).mean((1, 3))
    n = min(v.shape[0] for v in out.values())
    return {k: v[:n, :n] for k, v in out.items()}


def pin_mix(base, ypos, xpos, near=4, far=6):
    d = ndimage.distance_transform_edt(base < PIN - 8)
    iy = np.clip(np.round(ypos).astype(int), 0, base.shape[0] - 1)
    ix = np.clip(np.round(xpos).astype(int), 0, base.shape[1] - 1)
    return 1 - smooth((d[np.ix_(iy, ix)] - near) / (far - near))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('tier')
    ap.add_argument('y0', type=int)
    ap.add_argument('x0', type=int)
    ap.add_argument('--size', type=int, default=2048)
    ap.add_argument('--out', default='')
    ap.add_argument('--crops', default='')
    a = ap.parse_args()
    S = a.size
    sl = (slice(a.y0, a.y0 + S), slice(a.x0, a.x0 + S))
    base = np.load(a.base)['ga'][sl].astype(np.float64)
    tier = np.load(a.tier)['ga'][sl].astype(np.float64)
    T, k = scene(base, tier)
    C = coarse_frames(T)
    C00 = C[(0, 0)]
    n = C00.shape[0]
    B = np.minimum(C00, PIN)
    m = 24
    idx = np.arange(n, dtype=float)
    names = ['catmull-rom', 'keys-1.0', 'lanczos3', 'bspline3', 'omoms3', 'bspline5', 'bspline7']
    res = {}
    pics = {}
    tot = {}
    inner = np.zeros((n, n), bool)
    inner[m:-m, m:-m] = True
    for (oy, ox) in ((1, 0), (0, 1), (1, 1)):
        truth = C[(oy, ox)]
        yp, xp = idx + 0.5 * oy, idx + 0.5 * ox
        core = truth >= PIN
        dist = ndimage.distance_transform_edt(~core)
        sigma = np.sqrt(GAIN * np.clip(truth, 0, None) + READ ** 2)
        valid = inner & (dist >= 1) & (dist <= 8) & (truth < PIN) & (truth >= 8 * sigma) & (truth > 16)
        base_used = valid & (truth < 0.5 * PIN)
        if (oy, ox) == (1, 1):
            print('coarse patch %d px, phase (0.5, 0.5): %d glint-core samples (truth >= pin), %d ring samples scored; ring truth median %.0f DN, core truth median %.0f DN, max %.0f DN' % (
                n, (core & inner).sum(), valid.sum(), np.median(truth[valid]), np.median(truth[core & inner]), truth.max()))
            pics['truth'] = truth
            pics['dist'] = dist
        cr_B = kern.gather(B, yp, xp, 'catmull-rom')
        cr_T = kern.gather(C00, yp, xp, 'catmull-rom')
        for name in names:
            KB = kern.gather(B, yp, xp, name)
            KT = kern.gather(C00, yp, xp, name)
            variants = {name: (KB, KT)}
            if name != 'catmull-rom':
                reach = 2 if not kern.KERNELS[name][2] else 5
                mp = pin_mix(B, yp, xp)
                mrB = ratio_mix(B, yp, xp, reach)
                mrT = ratio_mix(C00, yp, xp, reach)
                variants[name + '+pin'] = ((1 - mp) * KB + mp * cr_B, KT)
                variants[name + '+ratio'] = ((1 - mrB) * KB + mrB * cr_B, (1 - mrT) * KT + mrT * cr_T)
            for vn, (b_, t_) in variants.items():
                F = handover(b_, t_)
                for path, X, tr, wh in (('base', b_, np.minimum(truth, PIN), base_used), ('companion', t_, truth, valid), ('fused', F, truth, valid)):
                    r = X[wh] / tr[wh]
                    acc = tot.setdefault((vn, path), dict(n=0, dark25=0, dark10=0, neg=0, bright150=0, deficit=0.0, se=0.0, lo=[]))
                    acc['n'] += int(wh.sum())
                    acc['dark25'] += int((r <= 0.25).sum())
                    acc['dark10'] += int((r <= 0.10).sum())
                    acc['neg'] += int((r <= 0).sum())
                    acc['bright150'] += int((r >= 1.5).sum())
                    acc['deficit'] += float(np.clip(0.25 - r, 0, None).sum())
                    acc['se'] += float(((r - 1) ** 2).sum())
                    acc['lo'].append(float(np.percentile(r, 0.1)))
                if (oy, ox) == (1, 1):
                    pics[vn] = F
                    if 'pin' in vn:
                        res.setdefault(vn, {})['guard_share'] = float(np.mean(mp[m:-m, m:-m] > 0))
                    if 'ratio' in vn:
                        res.setdefault(vn, {})['guard_share'] = float(np.mean(mrT[m:-m, m:-m] > 0))
    for (vn, path), acc in tot.items():
        res.setdefault(vn, {})[path] = dict(n=acc['n'], dark25=acc['dark25'], dark10=acc['dark10'], neg=acc['neg'], bright150=acc['bright150'],
                                             deficit=acc['deficit'], rms=float(np.sqrt(acc['se'] / max(1, acc['n']))), p001=float(min(acc['lo'])))
    print('three half-photosite phases pooled; relative to the truth; dark = at or below that fraction of it')
    print('%-18s | base path: dark<=.25 <=.10 rms   | companion path: <=.25 <=.10 <=0  >=1.5  rms   | fused: <=.25 <=.10 <=0  >=1.5 deficit  rms    p0.1  | guard' % 'kernel')
    for vn, r in res.items():
        print('%-18s | %5d %5d %.4f | %5d %5d %5d %5d %.4f | %5d %5d %5d %5d %7.1f %.4f %+.3f | %s' % (
            vn, r['base']['dark25'], r['base']['dark10'], r['base']['rms'], r['companion']['dark25'], r['companion']['dark10'], r['companion']['neg'],
            r['companion']['bright150'], r['companion']['rms'], r['fused']['dark25'], r['fused']['dark10'], r['fused']['neg'], r['fused']['bright150'],
            r['fused']['deficit'], r['fused']['rms'], r['fused']['p001'], ('%.1f %%' % (100 * r['guard_share'])) if 'guard_share' in r else ''))
    if a.out:
        json.dump(dict(args=vars(a), ratio=k, results=res), open(a.out, 'w'), indent=1)
    if a.crops:
        d = pathlib.Path(a.crops)
        d.mkdir(parents=True, exist_ok=True)
        np.savez(d / 'glint-pics.npz', **{k_.replace('+', '_').replace('-', '_').replace('.', '_'): v.astype(np.float32) for k_, v in pics.items()})


if __name__ == '__main__':
    main()
