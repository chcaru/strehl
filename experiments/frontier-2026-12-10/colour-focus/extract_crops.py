"""Colour-focus lane: cut full-resolution R, Ga, Gb, B crops of a four-shot stack's base groups.

  python extract_crops.py <stack> <out folder> --crops name:y0:x0:size[,name:y0:x0:size...]
                          [--planes lo:hi] [--every N] [--workers N] [--margin 48]

Coordinates are in the assembled picture (active area less 2 px on every side; the audit's tile (j, i)
starts at y0 = 256 j, x0 = 256 i). Each crop is cut with ``margin`` px around it for registration.
Writes <out>/<name>/p<plane>.npz with R, Ga, Gb, B (float32, DN, black removed), clip (uint8) and the
commanded focus. The capture is only read.
"""
import argparse
import multiprocessing as mp
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_rgb as mr  # noqa: E402  (sets AUDIT_SCRATCH, imports the audit's loaders)
from measure_rgb import common, A7CR_SEQUENCE  # noqa: E402


def work(args):
    stack, out, g, crops, margin = args
    todo = [c for c in crops if not (pathlib.Path(out) / c[0] / ('p%04d.npz' % g['plane'])).exists()]
    if not todo:
        return g['plane'], 'exists'
    tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
    cfas, clips = [], []
    for name in g['files']:
        c, k, pattern, meta = common.decode(stack, name, tmp)
        cfas.append(c)
        clips.append(k)
    planes = mr.assemble_rgb(cfas, A7CR_SEQUENCE, pattern)
    cl = np.zeros(planes['R'].shape, bool)
    for k in clips:
        cl |= k[2:-2, 2:-2]
    H, W = cl.shape
    for name, y0, x0, size in todo:
        ya, xa = max(y0 - margin, 0), max(x0 - margin, 0)
        yb, xb = min(y0 + size + margin, H), min(x0 + size + margin, W)
        d = pathlib.Path(out) / name
        d.mkdir(parents=True, exist_ok=True)
        save = {c: planes[c][ya:yb, xa:xb] for c in mr.CH}
        np.savez(str(d / ('p%04d.part.npz' % g['plane'])), clip=cl[ya:yb, xa:xb].astype(np.uint8), target=np.array(g['target']),
                 origin=np.array([ya, xa]), crop=np.array([y0, x0, size]), **save)
        os.replace(str(d / ('p%04d.part.npz' % g['plane'])), str(d / ('p%04d.npz' % g['plane'])))
    return g['plane'], 'ok'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('out')
    ap.add_argument('--crops', required=True)
    ap.add_argument('--planes', default='')
    ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--margin', type=int, default=48)
    a = ap.parse_args()
    crops = []
    for c in a.crops.split(','):
        n, y0, x0, s = c.split(':')
        crops.append((n, int(y0), int(x0), int(s)))
    G = common.groups(a.stack)
    lo, hi = (int(v) for v in a.planes.split(':')) if a.planes else (-10 ** 9, 10 ** 9)
    by_plane = {}
    for g in G:
        if g['tier'] == 'base' and g['members'] == 4 and g['plane'] is not None and lo <= g['plane'] <= hi:
            by_plane[g['plane']] = g
    seq = [by_plane[p] for p in sorted(by_plane)][::a.every]
    print('planes', len(seq), 'crops', crops, flush=True)
    with mp.Pool(a.workers) as pool:
        for plane, st in pool.imap_unordered(work, [(a.stack, a.out, g, crops, a.margin) for g in seq]):
            print(plane, st, flush=True)


if __name__ == '__main__':
    main()
