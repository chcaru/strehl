"""Flat-area noise of two linear masters (lift off, lift on) on the same ROIs.

  python flat-noise.py <off master.tiff> <on master.tiff> [--out=result.json] [--plant=<sigma rel>]

ROIs first: 64 px tiles of the OFF master, away from the frame edge, classed by luma level against
its 99.5th percentile (ground under 1 %, body over 5 %), and within each class the 40 tiles of
lowest relative gradient energy (mean squared central difference of luma over the tile's squared
level), not touching each other. The same ROIs are read in both masters.

Per ROI and channel: the standard deviation of the high-pass x - box5(x) (its own 5x5 mean),
inner 56 px. Reported: on/off ratio per ROI, median and quartiles over ROIs, per class and channel.

Control (--plant): Gaussian noise of `sigma rel` times each ROI's channel level added to the OFF
master in place of the ON master; the ratio must read sqrt(1 + 0.96 p^2 / s0^2) as predicted
from the off arm's own s0 (white noise through x - box5(x) keeps 24/25 of its variance). It is
printed beside the measurement.

How it can be fooled: a change that blurs reads as less noise; ROIs picked on the off arm carry
the off arm's own artefacts (a period-2 pattern the lift removes would read as noise removed);
and a flat ROI with texture under the noise reads texture too.
"""
import json
import sys

import numpy as np
import tifffile

TS = 64
INNER = 4
N_PER_CLASS = 40


def box5(x):
    c = np.cumsum(np.cumsum(np.pad(x, ((3, 2), (3, 2)), mode='edge'), 0), 1)
    return (c[5:, 5:] - c[:-5, 5:] - c[5:, :-5] + c[:-5, :-5]) / 25.0


def hp_std(t):
    r = t - box5(t)
    return float(r[INNER:-INNER, INNER:-INNER].std())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--') and '=' in a)
    off = tifffile.imread(args[0]).astype(np.float32)
    on = tifffile.imread(args[1]).astype(np.float32) if len(args) > 1 else None
    h, w, _ = off.shape
    luma = off.mean(2)
    ny, nx = h // TS, w // TS
    tl = luma[:ny * TS, :nx * TS].reshape(ny, TS, nx, TS).transpose(0, 2, 1, 3)
    level = tl.mean((2, 3))
    gx = np.diff(luma, axis=1)[:ny * TS, :nx * TS - 1]
    gy = np.diff(luma, axis=0)[:ny * TS - 1, :nx * TS]
    g2 = np.zeros((ny, nx))
    for j in range(ny):
        for i in range(nx):
            a = gx[j * TS:(j + 1) * TS, i * TS:(i + 1) * TS - 1]
            b = gy[j * TS:(j + 1) * TS - 1, i * TS:(i + 1) * TS]
            g2[j, i] = (np.mean(a * a) + np.mean(b * b)) / max(level[j, i], 1e-9) ** 2
    top = np.percentile(luma, 99.5)
    inner = np.zeros((ny, nx), bool)
    inner[2:-2, 2:-2] = True
    classes = {'ground': inner & (level < 0.01 * top) & (level > 0), 'body': inner & (level > 0.05 * top)}
    rng = np.random.default_rng(7)
    plant = float(opt['plant']) if 'plant' in opt else None
    res = {'off': args[0], 'on': args[1] if len(args) > 1 else None, 'tile': TS, 'classes': {}}
    for cname, m in classes.items():
        order = np.argsort(np.where(m, g2, np.inf), axis=None)
        taken = np.zeros((ny, nx), bool)
        rois = []
        for k in order:
            j, i = divmod(int(k), nx)
            if not m[j, i] or len(rois) >= N_PER_CLASS:
                break
            if taken[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2].any():
                continue
            taken[j, i] = True
            rois.append((j, i))
        per = {ch: [] for ch in range(3)}
        pred = {ch: [] for ch in range(3)}
        for j, i in rois:
            ys, xs = slice(j * TS, (j + 1) * TS), slice(i * TS, (i + 1) * TS)
            for ch in range(3):
                t0 = off[ys, xs, ch]
                s0 = hp_std(t0)
                if plant is not None:
                    p = plant * max(float(t0.mean()), 1e-6)
                    t1 = t0 + rng.normal(0, p, t0.shape).astype(np.float32)
                    pred[ch].append(float(np.sqrt(1 + 0.96 * p * p / max(s0 * s0, 1e-30))))
                else:
                    t1 = on[ys, xs, ch]
                per[ch].append(hp_std(t1) / max(s0, 1e-30))
        out = {'rois_xy': [(int(i * TS), int(j * TS)) for j, i in rois],
               'level_median': float(np.median([level[j, i] for j, i in rois])),
               'rel_grad_energy_max': float(max(g2[j, i] for j, i in rois))}
        for ch, name in enumerate('rgb'):
            v = np.array(per[ch])
            q = np.percentile(v, [25, 50, 75])
            out[name] = {'median': round(float(q[1]), 4), 'q25': round(float(q[0]), 4), 'q75': round(float(q[2]), 4),
                         'min': round(float(v.min()), 4), 'max': round(float(v.max()), 4)}
            line = f'{cname} {name}: on/off median {q[1]:.4f} (quartiles {q[0]:.4f}-{q[2]:.4f}, range {v.min():.4f}-{v.max():.4f}) over {len(v)} ROIs'
            if plant is not None:
                out[name]['predicted_median'] = round(float(np.median(pred[ch])), 4)
                line += f'; predicted {np.median(pred[ch]):.4f}'
            print(line)
        res['classes'][cname] = out
        print(f'{cname}: {len(rois)} ROIs, median level {out["level_median"]:.5g}, first ROIs (x, y) {out["rois_xy"][:6]}')
    if 'out' in opt:
        with open(opt['out'], 'w') as f:
            json.dump(res, f, indent=1)


main()
