"""Resample lane: decode four-shot groups of a capture and keep their two assembled greens.

  python prep.py <stack folder> <out folder> --planes 55:63 [--tiers base,highlight] [--workers 4]

Per group one ``p<plane>-<tier>-<shutter>.npz`` with ``ga`` and ``gb`` (int16, black removed, full
resolution, the audit's nominal assembly: ``bands.assemble_greens`` with the A7CR's fixed member
sequence; green_a at each site is the G1 member's sample, green_b the G2 member's, so the two carry
independent noise), ``res`` (each member's measured global sub-photosite residual against member 0,
G1 and G2 lattices, photosites (y, x)) and the group's journal entry. The capture is only read; RAWs
are restored into scratch and deleted after decoding (``common.decode``).
"""
import argparse
import json
import multiprocessing as mp
import os
import pathlib
import sys
import time

import numpy as np

AUDIT = pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'capture'
sys.path.insert(0, str(AUDIT))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\frontier\resample\tmp')
import bands  # noqa: E402
import common  # noqa: E402
import register  # noqa: E402


def work(args):
    stack, out, g = args
    name = 'p%03d-%s-%s' % (g['plane'], g['tier'], ('%.4f' % g['shutter']).rstrip('0').rstrip('.'))
    path = pathlib.Path(out) / (name + '.npz')
    if path.exists():
        return name, 'exists'
    t0 = time.time()
    tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
    cfas, clips = [], []
    for f in g['files']:
        c, k, pattern, meta = common.decode(stack, f, tmp)
        cfas.append(c)
        clips.append(k)
    reg = register.member_residuals(cfas, clips, pattern)
    ga, gb, _, _ = bands.assemble_greens(cfas, reg['offsets'], pattern)
    res = np.array([[reg['global'][(m, c)] for c in register.COLOURS] for m in range(1, 4)])
    np.savez(str(path) + '.part.npz', ga=np.round(ga).astype(np.int16), gb=np.round(gb).astype(np.int16), res=res,
             offsets=np.array(reg['offsets']), group=json.dumps(g))
    os.replace(str(path) + '.part.npz', path)
    return name, 'ok %.0f s, residual rms %.3f px' % (time.time() - t0, float(np.sqrt(np.nanmean(res ** 2))))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('out')
    ap.add_argument('--planes', required=True)
    ap.add_argument('--tiers', default='base')
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    lo, hi = (int(v) for v in a.planes.split(':'))
    tiers = set(a.tiers.split(','))
    G = [g for g in common.groups(a.stack) if g['members'] == 4 and lo <= g['plane'] <= hi and g['tier'] in tiers]
    last = {}
    for g in G:                                   # a retake supersedes: keep the last group per (plane, tier, shutter)
        last[(g['plane'], g['tier'], g['shutter'])] = g
    jobs = [(a.stack, a.out, g) for g in last.values()]
    print('jobs', len(jobs), flush=True)
    with mp.Pool(a.workers) as pool:
        for name, st in pool.imap_unordered(work, jobs):
            print(name, st, flush=True)
