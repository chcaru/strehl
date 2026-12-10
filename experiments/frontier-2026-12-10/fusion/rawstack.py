"""Fusion lane, the engine-free route: a four-shot stack's RAWs -> per-tile through-focus powers -> crops of
the two assembled greens of every plane. Uses the audit capture lane's decode and assembly (nominal A7CR
sequence, no sub-photosite correction); nothing of the engine.

  python rawstack.py measure <stack> <name> [--workers 8] [--tier base] [--planes lo:hi]
  python rawstack.py tiles   <name> [--margin 12] [--max 64]
  python rawstack.py crops   <stack> <name> [--workers 8]
  python rawstack.py all     <stack> <name> [--workers 4]     measure and crops in one decode per plane
  (measure --every N decodes every Nth plane only, enough to choose tiles)

Outputs under C:/strehl-scratch/frontier/fusion/raw/<name>/: m/<index>.npz (per group: pair powers per
256 px tile), groups.json, tiles.json ([y0, x0] of 384 px crops in the assembled green's coordinates, i.e.
active area minus 2 px), tiles-meta.json, crops/<plane index>.npy (float32, n x 384 x 384 x 2: green from the
G1-site members, green from the G2-site members; their noise is independent, their motion is shared).
Plane index = order of the base groups along the journal (0-based).
"""
import argparse
import json
import multiprocessing as mp
import os
import pathlib
import sys
import time
import traceback

import numpy as np

SCR = pathlib.Path('C:/strehl-scratch/frontier/fusion')
os.environ.setdefault('AUDIT_SCRATCH', str(SCR / 'audit-tmp'))
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import bands  # noqa: E402
import common  # noqa: E402
import register  # noqa: E402

CROP = 384


def base_groups(stack, tier='base'):
    """`stack` may be several capture folders joined by ';' (tonight's dense stacks came in three chunks):
    their groups are concatenated in focus-position order and each carries its own folder."""
    allg = []
    for folder in str(stack).split(';'):
        G = common.groups(folder)
        out = [g for g in G if g['tier'] == tier and g['members'] == 4]
        # one group per plane: the last taken (a retake supersedes)
        by = {}
        for g in out:
            by[g['plane'] if g['plane'] is not None else len(by)] = g
        for k in sorted(by):
            g = dict(by[k])
            g['stack'] = folder
            allg.append(g)
    if ';' in str(stack):
        allg.sort(key=lambda g: g['target'])
    return allg


def assemble(stack, g):
    tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
    cfas, clips = [], []
    for nm in g['files']:
        c, k, pattern, meta = common.decode(g.get('stack', stack), nm, tmp)
        cfas.append(c)
        clips.append(k)
    ga, gb, sa, sb = bands.assemble_greens(cfas, register.A7CR_SEQUENCE, pattern)
    cl = np.zeros(ga.shape, bool)
    for k in clips:
        cl |= k[2:-2, 2:-2]
    return ga, gb, cl


def work_measure(args):
    stack, out, pi, g = args
    path = pathlib.Path(out) / 'm' / ('%04d.npz' % pi)
    if path.exists():
        return pi, 'exists'
    try:
        ga, gb, cl = assemble(stack, g)
        pp = bands.pair_powers(ga, gb)
        ny, nx = pp['level'].shape
        clip_frac = cl[:ny * 256, :nx * 256].reshape(ny, 256, nx, 256).mean((1, 3))
        np.savez_compressed(str(path) + '.part.npz', cross=pp['cross'].astype(np.float32), auto=pp['auto'].astype(np.float32),
                            level=pp['level'].astype(np.float32), peak=pp['peak'].astype(np.float32), clip=clip_frac.astype(np.float32))
        os.replace(str(path) + '.part.npz', path)
        return pi, 'ok'
    except Exception:
        return pi, 'error ' + traceback.format_exc()


def work_crops(args):
    stack, out, pi, g, tiles = args
    path = pathlib.Path(out) / 'crops' / ('%04d.npy' % pi)
    if path.exists():
        return pi, 'exists'
    try:
        ga, gb, cl = assemble(stack, g)
        arr = np.zeros((len(tiles), CROP, CROP, 2), np.float32)
        for n, (y0, x0) in enumerate(tiles):
            arr[n, :, :, 0] = ga[y0:y0 + CROP, x0:x0 + CROP]
            arr[n, :, :, 1] = gb[y0:y0 + CROP, x0:x0 + CROP]
        np.save(str(path) + '.part.npy', arr)
        os.replace(str(path) + '.part.npy', path)
        return pi, 'ok'
    except Exception:
        return pi, 'error ' + traceback.format_exc()


def work_all(args):
    """One decode per plane: the per-tile powers and levels (m file) and the crops."""
    stack, out, pi, g, tiles = args
    mpath = pathlib.Path(out) / 'm' / ('%04d.npz' % pi)
    cpath = pathlib.Path(out) / 'crops' / ('%04d.npy' % pi)
    if mpath.exists() and cpath.exists():
        return pi, 'exists'
    try:
        ga, gb, cl = assemble(stack, g)
        if not mpath.exists():
            pp = bands.pair_powers(ga, gb)
            ny, nx = pp['level'].shape
            clip_frac = cl[:ny * 256, :nx * 256].reshape(ny, 256, nx, 256).mean((1, 3))
            np.savez_compressed(str(mpath) + '.part.npz', cross=pp['cross'].astype(np.float32), auto=pp['auto'].astype(np.float32),
                                level=pp['level'].astype(np.float32), peak=pp['peak'].astype(np.float32), clip=clip_frac.astype(np.float32))
            os.replace(str(mpath) + '.part.npz', mpath)
        if not cpath.exists():
            arr = np.zeros((len(tiles), CROP, CROP, 2), np.float32)
            for n, (y0, x0) in enumerate(tiles):
                arr[n, :, :, 0] = ga[y0:y0 + CROP, x0:x0 + CROP]
                arr[n, :, :, 1] = gb[y0:y0 + CROP, x0:x0 + CROP]
            np.save(str(cpath) + '.part.npy', arr)
            os.replace(str(cpath) + '.part.npy', cpath)
        return pi, 'ok'
    except Exception:
        return pi, 'error ' + traceback.format_exc()


def run_pool(fn, jobs, workers):
    t0 = time.time()
    with mp.Pool(workers) as pool:
        for n, (pi, st) in enumerate(pool.imap_unordered(fn, jobs)):
            if st != 'exists':
                print('%d/%d plane %d %s (%.0f s)' % (n + 1, len(jobs), pi, st[:1500], time.time() - t0), flush=True)


def gauss_peak(z, e):
    sys.path.insert(0, str(HERE))
    import fz
    return fz.gauss_peak(z, e)


def choose_tiles(name, margin, most, glints=0, min_snr=50.0, max_w=0.5, max_clip=0.0):
    out = SCR / 'raw' / name
    G = json.load(open(out / 'groups.json'))
    n = len(G)
    files = sorted((out / 'm').glob('*.npz'))
    idx = np.array([int(f.stem) for f in files])
    d = [np.load(f) for f in files]
    cross = np.stack([x['cross'] for x in d])      # planes, ny, nx, 3
    auto = np.stack([x['auto'] for x in d])
    level = np.stack([x['level'] for x in d])
    clip = np.stack([x['clip'] for x in d])
    ny, nx = level.shape[1:]
    rows = []
    for j in range(ny):
        for i in range(nx):
            e = np.maximum(cross[:, j, i, 0] + cross[:, j, i, 1], 0)
            D, w, A = gauss_peak(idx.astype(float), e)
            if not np.isfinite(D):
                continue
            k0 = int(np.argmin(np.abs(idx - D)))
            noise = (auto[k0, j, i] - cross[k0, j, i])
            snr = cross[k0, j, i] / np.maximum(noise, 1e-12)
            clipped = clip[max(k0 - 6, 0):k0 + 7, j, i].max()
            rows.append(dict(j=j, i=i, D=float(D), w=float(w), level=float(level[k0, j, i]), snr=[float(v) for v in snr],
                             signal=[float(v) for v in cross[k0, j, i]], clipped=float(clipped)))
    lo, hi = idx.min() + margin, idx.max() - margin
    span = float(idx.max() - idx.min() + 1)
    ok = [r for r in rows if lo <= r['D'] <= hi and 1.0 < r['w'] < max_w * span and r['clipped'] <= max_clip and r['snr'][0] > min_snr]
    ok.sort(key=lambda r: -r['signal'][1])
    ok = ok[:most]
    H, W = 6336 - 4, 9504 - 4
    tiles, meta = [], []
    for r in ok:
        y0 = int(min(max(r['j'] * 256 - 64, 0), H - CROP))
        x0 = int(min(max(r['i'] * 256 - 64, 0), W - CROP))
        tiles.append([y0, x0])
        meta.append(dict(kind='subject', **r))
    # tiles with glints (some clipping near focus), for the model-failure statistics; never in the SNR tables
    gl = [r for r in rows if lo <= r['D'] <= hi and 1.0 < r['w'] < max_w * span and max_clip < r['clipped'] < 0.05 and r['snr'][0] > min_snr]
    gl.sort(key=lambda r: -r['clipped'])
    for r in gl[:glints]:
        y0 = int(min(max(r['j'] * 256 - 64, 0), H - CROP))
        x0 = int(min(max(r['i'] * 256 - 64, 0), W - CROP))
        tiles.append([y0, x0])
        meta.append(dict(kind='glint', **r))
    lv = level.mean(0)
    dark = sorted(((lv[j, i], j, i) for j in range(1, ny - 1) for i in range(1, nx - 1)))[:6]
    for v, j, i in dark:
        tiles.append([j * 256 - 64, i * 256 - 64])
        meta.append(dict(kind='ground', j=j, i=i, level=float(v)))
    json.dump(tiles, open(out / 'tiles.json', 'w'))
    json.dump(meta, open(out / 'tiles-meta.json', 'w'))
    print('tiles with a fitted peak', len(rows), 'eligible', len([r for r in rows if lo <= r['D'] <= hi]), 'kept', len(ok), 'glint', len([m for m in meta if m['kind'] == 'glint']), 'ground', len(dark))
    if ok:
        print('D range', min(r['D'] for r in ok), max(r['D'] for r in ok), 'median w', float(np.median([r['w'] for r in ok])),
              'median level', float(np.median([r['level'] for r in ok])), 'median SNR', np.median([r['snr'] for r in ok], 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('op')
    ap.add_argument('a')
    ap.add_argument('b', nargs='?')
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--tier', default='base')
    ap.add_argument('--planes', default='')
    ap.add_argument('--margin', type=float, default=12)
    ap.add_argument('--max', type=int, default=64)
    ap.add_argument('--glints', type=int, default=0)
    ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--max-clip', type=float, default=0.0)
    ap.add_argument('--min-snr', type=float, default=50.0)
    ap.add_argument('--max-w', type=float, default=0.5)
    a = ap.parse_args()
    if a.op == 'tiles':
        choose_tiles(a.a, a.margin, a.max, a.glints, a.min_snr, a.max_w, a.max_clip)
        return
    stack, name = a.a, a.b
    out = SCR / 'raw' / name
    (out / 'm').mkdir(parents=True, exist_ok=True)
    (out / 'crops').mkdir(parents=True, exist_ok=True)
    G = base_groups(stack, a.tier)
    json.dump(G, open(out / 'groups.json', 'w'), indent=0)
    lo, hi = (int(v) for v in a.planes.split(':')) if a.planes else (0, len(G) - 1)
    sel = [(pi, g) for pi, g in enumerate(G) if lo <= pi <= hi and (pi - lo) % a.every == 0]
    print('base groups', len(G), 'selected', len(sel), flush=True)
    if a.op == 'measure':
        run_pool(work_measure, [(stack, str(out), pi, g) for pi, g in sel], a.workers)
    elif a.op == 'crops':
        tiles = json.load(open(out / 'tiles.json'))
        run_pool(work_crops, [(stack, str(out), pi, g, tiles) for pi, g in sel], a.workers)
    elif a.op == 'all':
        tiles = json.load(open(out / 'tiles.json'))
        run_pool(work_all, [(stack, str(out), pi, g, tiles) for pi, g in sel], a.workers)


if __name__ == '__main__':
    main()
