"""Per-group brightness of a capture, from the RAWs.

  python flux.py <capture folder> <out.npz> [--workers 8] [--tiers base,highlight] [--every N]

For every four-shot group (or single RAW) of the capture: decode each member (the audit's common.decode:
active area, black removed), and per member and CFA channel (R, G1, G2, B) keep
  - block means over 128 x 128 photosites (64 x 64 lattice samples): (members, 4, 49, 74)
  - row-bin means over 16 lattice rows, all columns: (members, 4, 198)   (for the readout x ripple term)
  - the share of the block's photosites that are clipped (any channel): (members, 49, 74)
plus the group's journal entry (plane, tier, shutter, iso, time, focus). The capture folder is only read;
restored RAWs live in the lane's scratch for the length of one decode.
"""
import argparse
import json
import multiprocessing as mp
import os
import pathlib
import sys
import time

import numpy as np

os.environ.setdefault('AUDIT_SCRATCH', 'C:/strehl-scratch/frontier/photometric/audit')
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

CH = ('R', 'G1', 'G2', 'B')
B = 64      # lattice samples per block
RB = 16     # lattice rows per row bin


def one(args):
    stack, gi, g = args
    tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
    blocks, rows, clips = [], [], []
    for name in g['files']:
        cfa, clip, pattern, meta = common.decode(stack, name, tmp)
        bm, rm = [], []
        for c in CH:
            lat, _ = common.lattice(cfa, pattern, c)
            H, W = lat.shape
            by, bx = H // B, W // B
            bm.append(lat[:by * B, :bx * B].reshape(by, B, bx, B).mean((1, 3)))
            nr = H // RB
            rm.append(lat[:nr * RB].reshape(nr, RB, W).mean((1, 2)))
        H2, W2 = clip.shape
        by, bx = H2 // (2 * B), W2 // (2 * B)
        clips.append(clip[:by * 2 * B, :bx * 2 * B].reshape(by, 2 * B, bx, 2 * B).mean((1, 3)).astype(np.float32))
        blocks.append(np.stack(bm))
        rows.append(np.stack(rm))
    return gi, np.stack(blocks).astype(np.float32), np.stack(rows).astype(np.float32), np.stack(clips)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('out')
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--tiers', default='base,highlight')
    ap.add_argument('--every', type=int, default=1)
    a = ap.parse_args()
    G = common.groups(a.stack)
    tiers = set(a.tiers.split(','))
    sel = [(i, g) for i, g in enumerate(G) if g['tier'] in tiers and (g['plane'] - 1) % a.every == 0]
    n = len(sel[0][1]['files'])
    sel = [(i, g) for i, g in sel if len(g['files']) == n]
    t0 = time.time()
    out = {}
    with mp.Pool(a.workers) as pool:
        for k, (gi, bl, ro, cl) in enumerate(pool.imap_unordered(one, [(a.stack, i, g) for i, g in sel])):
            out[gi] = (bl, ro, cl)
            if k % 20 == 0:
                print('%d/%d %.0f s' % (k + 1, len(sel), time.time() - t0), flush=True)
    order = [i for i, _ in sel]
    np.savez_compressed(a.out, blocks=np.stack([out[i][0] for i in order]), rows=np.stack([out[i][1] for i in order]),
                        clip=np.stack([out[i][2] for i in order]),
                        journal=json.dumps([{k: G[i][k] for k in ('group', 'plane', 'tier', 'target', 'shutter', 'iso', 'at', 'files', 'focus')}
                                            for i in order]))
    print('wrote', a.out, len(order), 'groups', '%.0f s' % (time.time() - t0))


if __name__ == '__main__':
    main()
