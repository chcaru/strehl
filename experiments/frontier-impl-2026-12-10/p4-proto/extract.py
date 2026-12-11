"""Lane p4-proto: CFA crops of every group of stillD (the research prototype's extract, into this lane's scratch).

  python -X faulthandler extract.py [--workers 6]

Writes C:/strehl-scratch/impl/p4-proto/crops/gNN.npy (tiles, 4 members, 480, 480) int16 and meta.json, plus
clip counts per tile and member. Tiles: fusion/results/member-tiles.json, as the prototype read them.
"""
import json
import multiprocessing as mp
import os
import sys

import numpy as np

from common_p4 import ea, SCR, STACK


def one(args):
    import rawstack as rs
    gi, g, tiles = args
    N, P = ea.N, ea.P
    tmp = SCR / 'tmp' / ('w%d' % os.getpid())
    out = np.zeros((len(tiles), 4, N, N), np.int16)
    clips = np.zeros((len(tiles), 4), int)
    pattern = None
    for k, nm in enumerate(g['files']):
        c, clip, pattern, meta = rs.common.decode(g.get('stack', STACK), nm, tmp)
        assert np.abs(c - np.round(c)).max() < 1e-3 and c.max() < 32000 and c.min() > -32000
        for t, (y0, x0) in enumerate(tiles):
            out[t, k] = np.round(c[y0 - P:y0 - P + N, x0 - P:x0 - P + N]).astype(np.int16)
            clips[t, k] = int(clip[y0 - P:y0 - P + N, x0 - P:x0 - P + N].sum())
    np.save(SCR / 'crops' / ('g%02d.npy' % gi), out)
    return gi, pattern, clips.tolist(), g['files'], g.get('at')


def main():
    import rawstack as rs
    opt = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    meta = json.load(open(ea.FUS / 'results' / 'member-tiles.json'))
    tiles = [(int(y), int(x)) for y, x in meta['tiles']]
    (SCR / 'crops').mkdir(parents=True, exist_ok=True)
    groups = rs.base_groups(STACK)
    jobs = [(i, g, tiles) for i, g in enumerate(groups)]
    clips, files, at = {}, {}, {}
    pattern = None
    with mp.Pool(int(opt.get('--workers', 6))) as pool:
        for gi, pattern, cl, fl, t in pool.imap_unordered(one, jobs):
            clips[gi], files[gi], at[gi] = cl, fl, t
            print('group', gi, 'pattern', pattern, 'clipped photosites in tiles', int(np.sum(cl)), flush=True)
    json.dump({'pattern': pattern, 'groups': len(groups), 'tiles': tiles, 'kind': meta['kind'],
               'clips': [clips[i] for i in range(len(groups))], 'files': [files[i] for i in range(len(groups))],
               'at': [at[i] for i in range(len(groups))]}, open(SCR / 'crops' / 'meta.json', 'w'))


if __name__ == '__main__':
    main()
