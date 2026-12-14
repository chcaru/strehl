"""Lane restore-gear, round 7, part B2: one capture rendered two ways (the shipped joint fit, and the changed fit
under STREHL_RESTORE_JOINT_CHANNELS), scored against a blind unsharp mask of the shipped render matched in noise.

  python single_mask.py <out.json> <shipped tag> <changed tag> [<off tag>]

Two renders of one capture share their pixels, so a ratio of their ring powers on the same tile is the change the
fit makes to signal and noise together. Tiles: 256 px on the shipped render, classes as measure5.py `same` (subject =
level over 0.08 of the 99th percentile; textured = top tenth of 0.15-0.35 power over level squared; smooth = lowest
third, the flat-ROI class; dark = lowest third of level; ground = below 0.08 of the top).

Noise in one capture: past the cutoff (about 0.40-0.47 cycles/px here) diffraction passes nothing, so ring 4 (0.35-
0.50) on textured tiles is mostly noise in both renders. The blind mask H = 1 + k (1 - exp(-2 pi^2 f^2)) (Gaussian
sigma 1 px) is applied to the shipped render's tiles in the Fourier domain, with k found by bisection so that its
ring-4 power on textured tiles over the shipped render's equals the changed render's (matched in noise). "Detail over
the mask" = the changed render's ring amplitude over the mask's, on textured tiles: over 1 where the changed fit adds
more in rings 1 to 3 than a plain sharpen that costs the same high-band noise. Flat-ROI control first: on smooth and
dark tiles the restoration's noise gate keeps it closed, so the changed render must read 1 there.
How it can be fooled: ring 4 still holds some signal below the cutoff (0.35-0.40), so the match is approximate; the
gate keeps the restoration's lift off noise-like places and a plain mask has none.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

SCR = pathlib.Path('C:/strehl-scratch/impl/restore-gear')
T = 256
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in RINGS]
HANN = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)
G = 1 - np.exp(-2 * np.pi ** 2 * FR ** 2)


def master(tag):
    return tifffile.memmap(str(SCR / 'out' / tag / 'master.tiff'))


def powers(img, pts, with_mask=False):
    P = np.zeros((len(pts), len(RINGS)))
    A1 = np.zeros_like(P)
    A2 = np.zeros_like(P)
    lv = np.zeros(len(pts))
    for i, (y, x) in enumerate(pts):
        t = np.asarray(img[y:y + T, x:x + T, :3], np.float32)
        lv[i] = t.mean()
        for c in range(3):
            f = np.abs(np.fft.fft2((t[..., c] - t[..., c].mean()) * HANN)) ** 2
            for k, mk in enumerate(MASKS):
                P[i, k] += f[mk].sum()
                if with_mask:
                    A1[i, k] += (f[mk] * G[mk]).sum()
                    A2[i, k] += (f[mk] * G[mk] ** 2).sum()
    return P, lv, A1, A2


def stat(v, boot=1000, seed=2):
    v = v[np.isfinite(v)]
    rng = np.random.default_rng(seed)
    j = rng.integers(0, len(v), (boot, len(v)))
    b = np.median(v[j], 1)
    return [float(np.median(v)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def main(out, ref, tag, off=None):
    a = master(ref)
    h, w = a.shape[:2]
    pts = [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]
    P0, lv, A1, A2 = powers(a, pts, with_mask=True)
    top = np.percentile(lv, 99)
    subj = lv > 0.08 * top
    tex = P0[:, 1:3].sum(1) / np.maximum(lv, 1e-9) ** 2
    t33, t90 = np.percentile(tex[subj], [33.3, 90])
    l33 = np.percentile(lv[subj], 33.3)
    cls = {'textured': subj & (tex >= t90), 'smooth': subj & (tex <= t33), 'dark': subj & (lv <= l33)}
    P1 = powers(master(tag), pts)[0]
    res = {'ref': ref, 'tag': tag, 'n': {k: int(v.sum()) for k, v in cls.items()}}
    amp = lambda x, y: np.sqrt(x / np.maximum(y, 1e-30))  # noqa: E731
    print('Flat-ROI control and the change, %s over %s (amplitude per ring, median [95 %%])' % (tag, ref))
    for cname in ('smooth', 'dark', 'textured'):
        m = cls[cname]
        res[cname] = [stat(amp(P1[m, k], P0[m, k])) for k in range(len(RINGS))]
        print('  %-9s n %4d  %s' % (cname, m.sum(), '  '.join('%.3f [%.3f, %.3f]' % tuple(s) for s in res[cname])))
    m = cls['textured']

    def masked(k):
        return P0 + 2 * k * A1 + k * k * A2

    target = np.median(P1[m, 3] / P0[m, 3])
    lo, hi = 0.0, 6.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if np.median(masked(mid)[m, 3] / P0[m, 3]) < target:
            lo = mid
        else:
            hi = mid
    k = 0.5 * (lo + hi)
    PM = masked(k)
    rows = []
    for r in range(len(RINGS)):
        d = float(np.median(amp(P1[m, r], P0[m, r])))
        dm = float(np.median(amp(PM[m, r], P0[m, r])))
        rows.append(dict(changed=d, mask=dm, over_mask=d / dm, over_mask_ci=stat(amp(P1[m, r], PM[m, r]))))
    res['mask'] = dict(k=k, matched_on='ring 4 power on textured tiles', rings=rows)
    print('Blind mask of %s matched to %s\'s ring-4 power on textured tiles: k %.3f' % (ref, tag, k))
    for r, row in enumerate(rows):
        print('  ring %d: changed %.3f | mask %.3f | changed over the mask %.3f [%.3f, %.3f]' % (
            r + 1, row['changed'], row['mask'], row['over_mask'], *row['over_mask_ci'][1:]))
    if off:
        Pu = powers(master(off), pts)[0]
        res['over_off'] = {}
        for t2, P in ((ref, P0), (tag, P1)):
            res['over_off'][t2] = [float(np.median(amp(P[m, r], Pu[m, r]))) for r in range(len(RINGS))]
            print('  %s over %s (unrestored), textured: %s' % (
                t2, off, ' / '.join('%.3f' % v for v in res['over_off'][t2])))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
