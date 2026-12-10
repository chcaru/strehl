"""Optics lane, part 3: reduce one chunk of a dense through-focus stack to tile spectra at two tile sizes.

  python dense_reduce.py <capture folder> <out folder> [--every N] [--workers 3]

The rig lane's reduce.py with one change: besides the audit's 256-px tiles the two assembled greens
are also measured on 64-px tiles (bands._powers with n = 64: the same windowing, normalisation, axis
exclusion and rings). Tonight's subject slopes about 1.3 focus units per px, so a 256-px tile spans
some 330 units of depth and its through-focus curve is the surface, not the lens; a 64-px tile spans
about 80.

Per four-shot group (decode, member residuals and green assembly are the audit's shared unit,
imported): <out>/<index>.npz with p256_* and p64_* (cross, auto per band; prof_cross, prof_auto per
0.02 ring; level), clip256, clip64 (share of clipped sites per tile), res_global. <out>/groups.json
holds the journal's groups. The capture folder is only read; RAWs are restored into scratch and
deleted after decoding. One reduction at a time on the host: the rig lane's reduce.lock is taken.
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

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\rig\audit')
import bands  # noqa: E402
import common  # noqa: E402
import register  # noqa: E402

KEEP = ('cross', 'auto', 'prof_cross', 'prof_auto', 'level')


def work(args):
    folder, out, gi, g = args
    path = pathlib.Path(out) / ('%04d.npz' % gi)
    if path.exists():
        return gi, 'exists', 0.0
    t0 = time.time()
    try:
        tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
        cfas, clips = [], []
        for name in g['files']:
            c, k, pattern, meta = common.decode(folder, name, tmp)
            cfas.append(c)
            clips.append(k)
        reg = register.member_residuals(cfas, clips, pattern)
        ga, gb, sa, sb = bands.assemble_greens(cfas, reg['offsets'], pattern)
        cl = np.zeros(ga.shape, bool)
        for k in clips:
            cl |= k[2:-2, 2:-2]
        save = {}
        for n in (256, 64):
            pp = bands._powers(ga, gb, n, 1.0)
            ny, nx = pp['level'].shape
            save.update({'p%d_%s' % (n, k): pp[k].astype(np.float32) for k in KEEP})
            save['clip%d' % n] = cl[:ny * n, :nx * n].reshape(ny, n, nx, n).mean((1, 3)).astype(np.float32)
        save['res_global'] = np.array([[reg['global'][(m, c)] for c in register.COLOURS] for m in range(1, 4)])
        np.savez_compressed(str(path) + '.part.npz', **save)
        os.replace(str(path) + '.part.npz', path)
        return gi, 'ok', time.time() - t0
    except Exception:
        return gi, 'error ' + traceback.format_exc(), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('out')
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--phase', type=int, default=0)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lockf = common.SCRATCH.parent / 'reduce.lock'
    while True:
        try:
            fd = os.open(str(lockf), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                import psutil
                if not psutil.pid_exists(int(lockf.read_text() or 0)):
                    lockf.unlink()
                    continue
            except (ValueError, OSError):
                pass
            time.sleep(5)
    try:
        G = common.groups(a.folder)
        json.dump(G, open(out / 'groups.json', 'w'), indent=0)
        jobs = [(a.folder, str(out), i, g) for i, g in enumerate(G) if g['members'] == 4 and i % a.every == a.phase % a.every]
        print('groups', len(G), 'jobs', len(jobs), flush=True)
        t0 = time.time()
        bad = 0
        with mp.Pool(min(a.workers, 3)) as pool:
            for n, (gi, st, dt) in enumerate(pool.imap_unordered(work, jobs)):
                if st not in ('ok', 'exists'):
                    bad += 1
                print('%d/%d group %d %s %.1f s (elapsed %.0f s)' % (n + 1, len(jobs), gi, st[:1500], dt, time.time() - t0), flush=True)
        print('reduced', sum(1 for j in jobs if (out / ('%04d.npz' % j[2])).exists()), 'of', len(jobs), 'errors', bad, flush=True)
    finally:
        lockf.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
