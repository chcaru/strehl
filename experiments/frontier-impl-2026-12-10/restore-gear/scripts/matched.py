"""Lane restore-gear, R3: one capture rendered with today's target and with the aperture-family target; the flat-ROI
control, then the fine grain at matched transfer on textured tiles, each with an input that makes it fail.

  python matched.py <out.json> <today tag> <new tag>

Tiles and classes as single_mask.py / measure5.py `same` (on the today render): smooth (lowest third of 0.15-0.35
power over level squared: the flat-ROI class), dark, textured (top tenth), ground. Two renders of one capture: a ring
power ratio on a tile is the change to signal and noise together.

1. Flat-ROI control: new over today on smooth tiles must read 1 where the noise gate holds the restoration off.
   Failing input: today's tiles through a plain unsharp mask (k 0.5, Gaussian sigma 1 px) read on the same tiles;
   it has no gate, so it must read over 1 there.
2. Fine grain at matched transfer, textured tiles: whichever render has the lower ring-3 (0.25-0.35 cycles/px)
   amplitude is passed through a blind unsharp mask H = 1 + k (1 - exp(-2 pi^2 f^2)), k by bisection until its
   ring-3 amplitude equals the other's (matched transfer); then ring 4 (0.35-0.50, mostly past the cutoff: grain)
   power, new over today, at that match. Under 1: at the same mid-band transfer the new target leaves less fine
   grain. Failing input: white noise of the textured tiles' own ring-4 level added to today's tiles must read about
   2 in ring 4 (the reading sees added grain) while ring 3 barely moves.
How it can be fooled: ring 4 still holds signal at 0.35-0.40 below the cutoff; the gate keeps lift off noise-like
places, a plain mask has none; one capture carries no repeat, so grain is ring-4 power, not a measured noise.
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
HANN2 = float((HANN.astype(np.float64) ** 2).sum())
NBIN = [int(m.sum()) for m in MASKS]


def master(tag):
    return tifffile.memmap(str(SCR / 'out' / tag / 'master.tiff'))


def powers(img, pts):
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
                A1[i, k] += (f[mk] * G[mk]).sum()
                A2[i, k] += (f[mk] * G[mk] ** 2).sum()
    return P, A1, A2, lv


def stat(v, boot=1000, seed=2):
    v = v[np.isfinite(v)]
    rng = np.random.default_rng(seed)
    j = rng.integers(0, len(v), (boot, len(v)))
    b = np.median(v[j], 1)
    return [float(np.median(v)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def fmt(s):
    return '%.3f [%.3f, %.3f]' % tuple(s)


def main(out, ref, tag):
    a = master(ref)
    h, w = a.shape[:2]
    pts = [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]
    P0, A10, A20, lv = powers(a, pts)
    P1, A11, A21, _ = powers(master(tag), pts)
    top = np.percentile(lv, 99)
    subj = lv > 0.08 * top
    tex = P0[:, 1:3].sum(1) / np.maximum(lv, 1e-9) ** 2
    t33, t90 = np.percentile(tex[subj], [33.3, 90])
    l33 = np.percentile(lv[subj], 33.3)
    cls = {'smooth': subj & (tex <= t33), 'dark': subj & (lv <= l33), 'textured': subj & (tex >= t90),
           'ground': lv <= 0.08 * top}
    amp = lambda x, y: np.sqrt(x / np.maximum(y, 1e-30))  # noqa: E731
    res = {'today': ref, 'new': tag, 'n': {k: int(v.sum()) for k, v in cls.items()}}
    print('1. Flat-ROI control: %s over %s, amplitude per ring (median [95 %%])' % (tag, ref))
    for cname in ('smooth', 'dark', 'ground', 'textured'):
        m = cls[cname]
        res[cname] = [stat(amp(P1[m, r], P0[m, r])) for r in range(len(RINGS))]
        print('  %-9s n %4d  %s' % (cname, m.sum(), '  '.join(fmt(s) for s in res[cname])))
    m = cls['smooth']
    plant = [stat(amp((P0 + 2 * 0.5 * A10 + 0.25 * A20)[m, r], P0[m, r])) for r in range(len(RINGS))]
    res['flat_plant'] = plant
    print('  failing input (today through an ungated mask, k 0.5), smooth: %s' % '  '.join(fmt(s) for s in plant))

    t = cls['textured']

    def masked(P, A1, A2, k):
        return P + 2 * k * A1 + k * k * A2

    r3_new = np.median(amp(P1[t, 2], P0[t, 2]))
    lower_is_new = r3_new < 1.0
    if lower_is_new:
        P, A1, A2, Pother, goal = P1, A11, A21, P0, 1.0  # lift new to today's ring-3 amplitude
    else:
        P, A1, A2, Pother, goal = P0, A10, A20, P1, 1.0  # lift today to new's
    lo, hi = 0.0, 6.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if np.median(amp(masked(P, A1, A2, mid)[t, 2], Pother[t, 2])) < goal:
            lo = mid
        else:
            hi = mid
    k = 0.5 * (lo + hi)
    PM = masked(P, A1, A2, k)
    new_m, today_m = (PM, P0) if lower_is_new else (P1, PM)
    rows = [dict(amplitude=stat(amp(new_m[t, r], today_m[t, r])), power=stat(new_m[t, r] / today_m[t, r]))
            for r in range(len(RINGS))]
    res['matched'] = dict(masked='new' if lower_is_new else 'today', k=k, ring3_new_over_today_unmatched=float(r3_new),
                          rings=rows)
    print('2. Matched transfer on textured tiles: %s masked (k %.3f) to equal ring-3 amplitude (unmatched new/today %.3f)'
          % ('the new render' if lower_is_new else 'today', k, r3_new))
    for r, row in enumerate(rows):
        print('  ring %d: amplitude new/today %s | power %s' % (r + 1, fmt(row['amplitude']), fmt(row['power'])))
    # failing input: white noise at the textured tiles' own ring-4 level added to today's
    level = np.median(P0[t, 3]) / (3 * HANN2 * NBIN[3])
    Pn = np.array([3 * level * HANN2 * NBIN[r] for r in range(len(RINGS))])
    plant2 = [stat((P0[t, r] + Pn[r]) / P0[t, r]) for r in range(len(RINGS))]
    res['grain_plant'] = plant2
    print('  failing input (white noise at the ring-4 level added to today), power: %s' % '  '.join(fmt(s) for s in plant2))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
