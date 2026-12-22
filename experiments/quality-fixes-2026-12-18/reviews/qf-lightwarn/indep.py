"""Review of qf-lightwarn: the light by a means that shares nothing with the lane's estimator.

    python -I indep.py <strehl-raw-archive.exe> <tmp dir> <out.tsv> <capture> [<first plane> <last plane>]

Every group of the planes (every try, every tier), every member: the .straw is restored into <tmp dir>, decoded with
rawpy (raw_image_visible copied inside the context), and the whole visible area is averaged over black: no blocks, no
median, no qualifying test, no clip test. Per frame: the mean per colour, the green mean of the left and right halves
and of the top and bottom halves, the green mean of the darkest-lit tenth of the frame (fixed 256 px tiles chosen on
the first frame read: the mostly out-of-focus surround), the share of photosites at or over 15 000, and the time the
group's capture event was written. A group's four members share one focus, and so do a plane's tries: between those no
focus change can move the numbers. Read only.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy

BLACK = 512.0


def read(archive, tmp, path):
    d = None
    if path.suffix == '.straw':
        d = tempfile.mkdtemp(prefix='i-', dir=tmp)
        subprocess.run([archive, 'restore', str(path), '--output-dir', d], check=True, capture_output=True)
        path = pathlib.Path(d) / path.name[:-6]
    try:
        with rawpy.imread(str(path)) as raw:
            v = raw.raw_image_visible.copy()
            pattern = raw.raw_colors_visible[:2, :2].copy()
    finally:
        if d:
            shutil.rmtree(d, ignore_errors=True)
    return v, pattern


def tiles(g, n=128):
    h, w = (g.shape[0] // n) * n, (g.shape[1] // n) * n
    return g[:h, :w].reshape(h // n, n, w // n, n).mean(axis=(1, 3))


def main():
    archive, tmp, out, cap = sys.argv[1:5]
    cap = pathlib.Path(cap)
    lo, hi = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, 10 ** 9)
    pathlib.Path(tmp).mkdir(parents=True, exist_ok=True)
    jobs = []
    for line in open(cap / 'events.jsonl', encoding='utf-8'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get('event') not in ('capture_buffered', 'capture_complete'):
            continue
        ex = e['data'].get('exposure') or {}
        for f in (e['data'].get('response') or {}).get('files') or []:
            if f.get('plane') is None or not lo <= f['plane'] <= hi:
                continue
            p = cap / (f['name'] + '.straw')
            p = p if p.is_file() else cap / f['name']
            if p.is_file():
                jobs.append((e['unix_ms'], f['plane'], e['data'].get('target'), f.get('tier') or 'base',
                             ex.get('shutter'), f.get('group_id') or f['name'], f.get('member_index', 1), p))
    dark = {}

    def one(j):
        v, pat = read(archive, tmp, j[-1])
        v = v.astype(np.float32) - BLACK
        c = [v[(k // 2)::2, (k % 2)::2] for k in range(4)]
        names = [int(pat[k // 2, k % 2]) for k in range(4)]
        r, b = c[names.index(0)], c[names.index(2)]
        gs = [c[k] for k in range(4) if names[k] in (1, 3)]
        g = 0.5 * (gs[0] + gs[1])
        t = tiles(g)
        key = (j[3], j[4])
        if key not in dark:
            order = np.argsort(t.ravel())
            dark[key] = order[len(order) // 10: len(order) // 5]
        h, w = g.shape
        return [float(x) for x in (r.mean(), g.mean(), b.mean(), g[:, :w // 2].mean(), g[:, w // 2:].mean(),
                                   g[:h // 2].mean(), g[h // 2:].mean(), t.ravel()[dark[key]].mean(),
                                   (v >= 15000 - BLACK).mean())]
    rows = []
    if jobs:
        first = {}
        for j in jobs:  # the surround tiles are fixed on each tier's first frame, before the threads start
            if (j[3], j[4]) not in first:
                first[(j[3], j[4])] = j
        for j in first.values():
            one(j)
    with ThreadPoolExecutor(3) as ex, open(out, 'w') as f:
        f.write('unix_ms\tplane\ttarget\ttier\tshutter\tgroup\tmember\tred\tgreen\tblue\tleft\tright\ttop\tbottom\t'
                'surround\thot\n')
        for j, m in zip(jobs, ex.map(one, jobs)):
            f.write('\t'.join(str(x) for x in j[:-1]) + '\t' + '\t'.join('%.5g' % x for x in m) + '\n')
            rows.append(m)
    print(cap.name, len(rows), 'frames', flush=True)


if __name__ == '__main__':
    main()
