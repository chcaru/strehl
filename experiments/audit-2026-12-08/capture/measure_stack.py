"""Measure every selected four-shot group of a stack: member placement, and the per-tile powers of the
assembled greens (``bands.pair_powers``) and of member 0's two green lattices (``bands.lattice_powers``).

  python measure_stack.py <stack folder> <out folder> [--tiers base,highlight] [--every N] [--workers N]

One ``<journal index>.npz`` per group in the out folder (resumable: existing files are skipped) and
``groups.json`` (the journal's groups). The capture folder is only read; RAWs are restored into the
lane's scratch and deleted after decoding.
"""
import argparse
import json
import multiprocessing as mp
import os
import pathlib
import time
import traceback

import numpy as np

import bands
import common
import register


def work(args):
    stack, out, gi, g = args
    path = pathlib.Path(out) / ('%04d.npz' % gi)
    if path.exists():
        return gi, 'exists', 0.0
    t0 = time.time()
    try:
        tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
        cfas, clips = [], []
        for name in g['files']:
            c, k, pattern, meta = common.decode(stack, name, tmp)
            cfas.append(c)
            clips.append(k)
        reg = register.member_residuals(cfas, clips, pattern)
        ga, gb, sa, sb = bands.assemble_greens(cfas, reg['offsets'], pattern)
        pp = bands.pair_powers(ga, gb)
        cl = np.zeros(ga.shape, bool)
        for k in clips:
            cl |= k[2:-2, 2:-2]
        ny, nx = pp['level'].shape
        clip_frac = cl[:ny * 256, :nx * 256].reshape(ny, 256, nx, 256).mean((1, 3))
        o1 = [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] == 'G1'][0]
        o2 = [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] == 'G2'][0]
        delta = ((o2[0] - o1[0]) / 2.0, (o2[1] - o1[1]) / 2.0)
        g1, _ = common.lattice(cfas[0], pattern, 'G1')
        g2, _ = common.lattice(cfas[0], pattern, 'G2')
        lp = bands.lattice_powers(g1, g2, delta)
        res_g = np.array([[reg['global'][(m, c)] for c in register.COLOURS] for m in range(1, 4)])       # 3, colours, 2
        res_r = np.array([[reg['regional'][(m, c)] for c in register.COLOURS] for m in range(1, 4)])     # 3, colours, ry, rx, 2
        eig = np.array([[reg['eig'][(m, c)] for c in register.COLOURS] for m in range(1, 4)])
        save = {'pair_' + k: v.astype(np.float32) for k, v in pp.items()}
        save.update({'lat_' + k: v.astype(np.float32) for k, v in lp.items() if k in ('cross', 'auto', 'prof_cross', 'prof_auto', 'level')})
        save.update(clip_frac=clip_frac.astype(np.float32), offsets=np.array(reg['offsets']), luma_shift=np.array(reg['luma_shift']),
                    res_global=res_g, res_regional=res_r.astype(np.float32), res_eig=eig.astype(np.float32),
                    raw_max=np.array(meta['raw_max']))
        np.savez_compressed(str(path) + '.part.npz', **save)
        os.replace(str(path) + '.part.npz', path)
        return gi, 'ok', time.time() - t0
    except Exception:
        return gi, 'error ' + traceback.format_exc(), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('out')
    ap.add_argument('--tiers', default='base,highlight')
    ap.add_argument('--every', type=int, default=1, help='every Nth plane')
    ap.add_argument('--planes', default='', help='lo:hi plane range (inclusive)')
    ap.add_argument('--workers', type=int, default=3)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    G = common.groups(a.stack)
    json.dump(G, open(out / 'groups.json', 'w'), indent=0)
    tiers = set(a.tiers.split(','))
    lo, hi = (int(v) for v in a.planes.split(':')) if a.planes else (-10 ** 9, 10 ** 9)
    jobs = [(a.stack, str(out), i, g) for i, g in enumerate(G)
            if g['tier'] in tiers and g['members'] == 4 and g['plane'] is not None and (g['plane'] - 1) % a.every == 0 and lo <= g['plane'] <= hi]
    print('groups', len(G), 'jobs', len(jobs), flush=True)
    t0 = time.time()
    with mp.Pool(a.workers) as pool:
        for n, (gi, st, dt) in enumerate(pool.imap_unordered(work, jobs)):
            if st != 'exists':
                print('%d/%d group %d %s %.1f s (elapsed %.0f s)' % (n + 1, len(jobs), gi, st[:2000], dt, time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
