"""Reviewer, Q5: why a variance factor cannot bring the filled sites' 4-sigma rate to the plain rate.

    python -I tails.py <map json> <out json> <flat folder>

Two disjoint pairs of one exposure (the longest). Per pair: blue D = A - k B, minus its 33 x 33 box mean (the
lane's residual), e2 = D^2 / (1 + k^2), line fitted to e2 against level on plain rows. A site is flagged when
e2 > 16 x line (plain rows) or > 16 x line x factor (filled rows; factor 0.59, the map's photon factor).
Reported per class: the rate in each pair, and how often a site flagged in pair 1 is flagged again in pair 2
(recurrence) against the rate (chance). Recurrence far above chance means the excess tail belongs to particular
sites (noisy sites), which a value the camera computes from nine sites cannot carry.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/p6/experiments/frontier-impl-2026-12-10/p6')
import filled_sites as FS  # noqa: E402

FS.SCRATCH = pathlib.Path('C:/strehl-scratch/impl/p6-review/raw')


def flags(A, B, filled_rows, factor):
    k = float(A.mean() / B.mean())
    d = A - k * B
    d -= ndimage.uniform_filter(d, 33, mode='nearest')
    e2 = d * d / np.float32(1 + k * k)
    m = 0.5 * (A + k * B)
    plain = ~filled_rows
    mm, vv = m[plain][:, ::3].ravel(), e2[plain][:, ::3].ravel()
    edges = np.linspace(*np.percentile(mm, [1, 99]), 25)
    idx = np.clip(np.digitize(mm, edges) - 1, 0, 23)
    n = np.bincount(idx, minlength=24)
    ok = n > 500
    sv = np.bincount(idx, weights=np.minimum(vv, np.percentile(vv, 99.9)), minlength=24)
    sm = np.bincount(idx, weights=mm, minlength=24)
    a, b = np.polyfit(sm[ok] / n[ok], sv[ok] / n[ok], 1)
    line = np.maximum(a * m + b, 1.0)
    scale = np.where(filled_rows, np.float32(factor), np.float32(1.0))[:, None]
    f = e2 > 16.0 * line * scale
    f[:40] = f[-40:] = False
    f[:, :40] = f[:, -40:] = False
    return f, float(m.mean())


def main():
    fs = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))['filled_sites']
    out, folder = sys.argv[2], pathlib.Path(sys.argv[3])
    frames = FS.frames_of(folder)
    longest = max(sh for *_, sh in frames)
    names = [nm for nm, _, _, sh in frames if sh == longest][:4]
    rows = set(fs['rows'])
    res = {'frames': names, 'shutter': longest}
    F = []
    for a, b in ((names[0], names[1]), (names[2], names[3])):
        (PA, _, g), (PB, _, _) = FS.decode(folder, a), FS.decode(folder, b)
        ay = g['active_area'][1]
        h = PA['B'].shape[0]
        filled_rows = np.array([(ay + 2 * r + 1) in rows for r in range(h)])
        f, lvl = flags(PA['B'], PB['B'], filled_rows, float(fs['variance_factor']))
        F.append(f)
        res.setdefault('blue level DN', []).append(round(lvl, 1))
    cls = {'filled': filled_rows, 'plain': ~filled_rows}
    for name, sel in cls.items():
        f1, f2 = F[0][sel], F[1][sel]
        r1, r2 = f1.mean(), f2.mean()
        rec = (f1 & f2).sum() / max(f1.sum(), 1)
        res[name] = {'rate pair 1': float(r1), 'rate pair 2': float(r2), 'flagged in pair 1, again in pair 2': float(rec),
                     'chance (rate)': float(r2), 'recurrence over chance': float(rec / max(r2, 1e-12)),
                     'share of pair-2 flags on sites flagged in pair 1': float((f1 & f2).sum() / max(f2.sum(), 1))}
    res['filled over plain, rate (with the map factor)'] = float(
        (res['filled']['rate pair 1'] + res['filled']['rate pair 2']) / (res['plain']['rate pair 1'] + res['plain']['rate pair 2']))
    # the plain rate with recurring sites removed
    once = {}
    for name, sel in cls.items():
        f1, f2 = F[0][sel], F[1][sel]
        once[name] = float(((f1 & ~f2).sum() + (f2 & ~f1).sum()) / (2 * f1.size))
    res['rates counting only sites flagged in one pair (filled, plain)'] = [once['filled'], once['plain']]
    res['filled over plain, recurring sites removed'] = once['filled'] / once['plain']
    print(json.dumps(res, indent=1))
    pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
