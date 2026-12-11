"""Lane p4-proto: the research prototype's three arms on every group, unchanged (ea.assemble_tile), into this
lane's scratch. Reproduces the research round's run.

  python -X faulthandler assemble.py [--workers 6]
"""
import json
import multiprocessing as mp
import sys
import time

import numpy as np

from common_p4 import ea, SCR


def one(gi):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    crops = np.load(SCR / 'crops' / ('g%02d.npy' % gi))
    d0 = ea.load_positions()[gi]
    nt = crops.shape[0]
    res = {arm: {c: np.zeros((nt, ea.CROP, ea.CROP), np.float32) for c in ('green', 'red')} for arm in 'abc'}
    ds = np.zeros((nt, 4, 2))
    for t in range(nt):
        out, d = ea.assemble_tile(crops[t], d0, meta['pattern'], meta['kind'][t] == 'textured')
        ds[t] = d
        for arm in 'abc':
            for c in ('green', 'red'):
                res[arm][c][t] = out[arm][c]
    (SCR / 'planes').mkdir(parents=True, exist_ok=True)
    for arm in 'abc':
        for c in ('green', 'red'):
            np.save(SCR / 'planes' / ('g%02d-%s-%s.npy' % (gi, arm, c)), res[arm][c])
    np.save(SCR / 'planes' / ('g%02d-d.npy' % gi), ds)
    return gi


def main():
    opt = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    t0 = time.time()
    with mp.Pool(int(opt.get('--workers', 6))) as pool:
        for gi in pool.imap_unordered(one, range(meta['groups'])):
            print('assembled group', gi, '%.0f s' % (time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
