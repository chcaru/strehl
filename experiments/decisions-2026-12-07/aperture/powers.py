"""Per-tile through-focus contrast of a stack's base planes (aperture lane, 2026-12-07).

  python powers.py offset <stack A> <stack B> <plane index>      -> the sensor offset of B against A
  python powers.py run <stack> <out.npz> <members, e.g. 1,3> <dy> <dx> [workers]

For each base plane of a four-shot stack (the last group taken at each focus position, the
highlight groups left out), for each listed member: the cross-spectrum of the two green lattices
per 128-sample tile and ring of spatial frequency over the squared mean level (measure.Contrast,
the survey's aperture-sharpness estimator: noise is independent between the lattices so it does
not enter the cross power in expectation; the level normalisation removes exposure), the auto
power of the same, the tile's mean level and its largest green value (glint screening is done
on tiles afterwards, never with a hard-edged mask: survey 2 section 3.5).

`dy dx` (even, sensor px) crop the frame's start so that two arms' tiles cover the same subject:
`offset` registers member 1 of plane k of B against plane k of A (similarity on 512 px tiles,
measure.register) and prints the rounded even offset.

The RAWs are read only: each archived RAW is restored to scratch, decoded and deleted.
"""
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'night-2026-12-07' / 'rig'))
import measure  # noqa: E402

measure.RAWDIR = pathlib.Path('C:/strehl-scratch/day/aperture/raw')
# Tile size in lattice samples (measure.TC, 128 by default); STREHL_TC=64 for 128 px tiles.
measure.TC = int(__import__('os').environ.get('STREHL_TC', measure.TC))


def base_planes(folder):
    """-> [(focus, {member: name})] for the base groups, the last group at each focus."""
    rows = measure.frames_of(folder)
    shutters = {}
    for r in rows:
        shutters[r[4]] = shutters.get(r[4], 0) + 1
    base = max(shutters, key=lambda s: (shutters[s], s))  # the commonest; on ties the longest
    groups = {}
    for focus, name, gid, member, shutter, t in rows:
        if shutter != base:
            continue
        groups.setdefault(gid, {'focus': focus, 't': t, 'm': {}})['m'][member] = name
    by_focus = {}
    for g in sorted(groups.values(), key=lambda g: g['t']):
        by_focus[g['focus']] = g  # the last taken wins (a retake replaces its plane)
    return [(f, by_focus[f]['m'], by_focus[f]['t']) for f in sorted(by_focus)]


_C = {}


def work(job):
    folder, name, dy, dx = job
    d = measure.load(folder, name)
    d['cfa'] = d['cfa'][dy:, dx:]
    d['pattern'] = np.roll(d['pattern'], (-dy % 2, -dx % 2), (0, 1))
    g, delta = measure.greens(d)
    key = (g.shape, delta)
    if key not in _C:
        _C[key] = measure.Contrast(g.shape[1:], delta)
    c = _C[key]
    cross, m = c.powers(g)
    # auto power (both lattices), for the cross/auto share
    a, b = c.tiles(g[0]), c.tiles(g[1])
    w = c.hann
    fa = np.fft.fft2((a - m[..., None, None]) * w)
    fb = np.fft.fft2((b - m[..., None, None]) * w)
    p = 0.5 * (np.abs(fa) ** 2 + np.abs(fb) ** 2)
    norm = (w ** 2).sum() * np.maximum(m, 1e-3) ** 2
    auto = np.stack([p[..., c.ring == r].sum(-1) for r in range(c.nb)], 2) / norm[..., None]
    tmax = c.tiles(g.max(0)).max((2, 3))
    return cross.astype(np.float32), auto.astype(np.float32), m.astype(np.float32), tmax.astype(np.float32)


def main():
    mode = sys.argv[1]
    if mode == 'offset':
        a, b, k = sys.argv[2], sys.argv[3], int(sys.argv[4])
        pa, pb = base_planes(a), base_planes(b)
        da = measure.load(a, pa[k][1][1])
        db = measure.load(b, pb[k][1][1])
        la, lb = measure.luma(da), measure.luma(db)
        tiles = measure.pick_tiles(la, 140, lb)
        fit, _ = measure.register(la, lb, tiles)
        print(json.dumps({'plane': k, 'focus_a': pa[k][0], 'focus_b': pb[k][0], 'fit': fit,
                          'even_dy': int(2 * round(fit['ty'] / 2)), 'even_dx': int(2 * round(fit['tx'] / 2))}, indent=1))
        return
    folder, out, members, dy, dx = sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(',')], int(sys.argv[5]), int(sys.argv[6])
    workers = int(sys.argv[7]) if len(sys.argv) > 7 else 8
    planes = base_planes(folder)
    jobs = [(folder, p[1][m], dy, dx) for p in planes for m in members]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(work, jobs))
    F, M = len(planes), len(members)
    cross = np.stack([r[0] for r in res]).reshape((F, M) + res[0][0].shape)
    auto = np.stack([r[1] for r in res]).reshape((F, M) + res[0][1].shape)
    level = np.stack([r[2] for r in res]).reshape((F, M) + res[0][2].shape)
    tmax = np.stack([r[3] for r in res]).reshape((F, M) + res[0][3].shape)
    np.savez_compressed(out, cross=cross, auto=auto, level=level, tmax=tmax,
                        focus=np.array([p[0] for p in planes], float), t_ms=np.array([p[2] for p in planes], float),
                        members=np.array(members), crop=np.array([dy, dx]), stack=str(folder))
    print(out, cross.shape)


if __name__ == '__main__':
    main()
