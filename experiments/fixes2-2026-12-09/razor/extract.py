"""Razor lane (fix2-razor-2026-12-09): cut fixed ROIs out of every member of every group of a capture.

  python extract.py <capture> <out.npz> [--tiers base,highlight] [--workers 3]

Read only: each archived RAW is restored into scratch by the audit's shared loader
(experiments/audit-2026-12-08/capture/common.decode: rawpy, raw_image_visible copied inside the
context, A7CR active area, black removed per site), cropped, and the restored file deleted at once.
ROIs are [top, left, height, width] in active-area photosites, even coordinates so every crop starts
on the same CFA phase as the active area. Saved per group g and member m: cfa_<roi>[g, m] float32
(black removed), clip_<roi>[g, m] bool, plus the group table (plane, tier, shutter, focus).
"""
import argparse
import json
import multiprocessing as mp
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\fix2-razor\audit')
import common  # noqa: E402

# active-area photosites; the product's output crops of e1m1 sit inside the first two (see razor.md)
ROIS = {
    'bevel_a': [2752, 5904, 512, 512],   # around e1m1 crop razor-edge x5950 y2800
    'bevel_b': [5152, 7232, 512, 512],   # around e1m1 crop razor-edge-low x7280 y5200
    'pla': [2352, 5152, 512, 512],       # around e1m1 crop pla x5200 y2400 (neutral-ish control)
    'body': [3200, 6600, 512, 512],      # blade body right of the bevel
}


def work(args):
    folder, gi, files = args
    tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
    out = {}
    pattern = None
    for mi, name in enumerate(files):
        c, k, pattern, meta = common.decode(folder, name, tmp)
        for r, (t, l, h, w) in ROIS.items():
            out[(r, mi)] = (c[t:t + h, l:l + w].copy(), k[t:t + h, l:l + w].copy())
    return gi, out, pattern


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('capture')
    ap.add_argument('out')
    ap.add_argument('--tiers', default='base,highlight')
    ap.add_argument('--workers', type=int, default=3)
    a = ap.parse_args()
    tiers = a.tiers.split(',')
    gs = [g for g in common.groups(a.capture) if g['tier'] in tiers and g['members'] == 4]
    n = len(gs)
    arrays = {}
    for r, (t, l, h, w) in ROIS.items():
        arrays['cfa_' + r] = np.zeros((n, 4, h, w), np.float32)
        arrays['clip_' + r] = np.zeros((n, 4, h, w), bool)
    pattern = None
    with mp.Pool(a.workers) as pool:
        for gi, out, pat in pool.imap_unordered(work, [(a.capture, i, g['files']) for i, g in enumerate(gs)]):
            pattern = pat
            for (r, mi), (c, k) in out.items():
                arrays['cfa_' + r][gi, mi] = c
                arrays['clip_' + r][gi, mi] = k
            print('group', gi, 'of', n, flush=True)
    table = [{k: g[k] for k in ('group', 'plane', 'tier', 'target', 'shutter', 'iso', 'files', 'focus')} for g in gs]
    np.savez(a.out, pattern=np.array(pattern), table=json.dumps(table), rois=json.dumps(ROIS), **arrays)
    print('wrote', a.out, n, 'groups')


if __name__ == '__main__':
    main()
