"""Glints per short group's member 1 (to pick groups with glints): python scan.py <capture> <index.json> <scratch> <out.json>"""
import json
import multiprocessing as mp
import pathlib
import sys

import glints


def count(args):
    src, g, scratch, k = args
    d = glints.load(src, g['members'][0], pathlib.Path(scratch) / ('s%d' % k))
    pts, pk = glints.seeds_of(d)
    n = int((pk > 120).sum())
    return {'ordinal': g['ordinal'], 'shutter_s': g['shutter_s'], 'seeds': len(pts), 'seeds_over_120': n}


if __name__ == '__main__':
    src = pathlib.Path(sys.argv[1])
    groups = [g for g in json.load(open(sys.argv[2])) if g['tier'] == 'short']
    with mp.Pool(6) as pool:
        res = pool.map(count, [(src, g, sys.argv[3], i % 6) for i, g in enumerate(groups)], chunksize=1)
    json.dump(res, open(sys.argv[4], 'w'), indent=0)
    for r in res:
        print(r)
